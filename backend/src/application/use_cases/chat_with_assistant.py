from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
import logging
import time

from src.application.dto import ChatStreamEvent, ChatTurnResult
from src.application.services import (
    DEFAULT_ANSWER_INSTRUCTION,
    AccessControl,
    AssistantRuntimeResolver,
    ContextRetriever,
    GroundedAnswerGenerator,
    SummarizerChat,
    UsageGovernance,
)
from src.application.services.chat_answer_steps import ChatAnswerSteps
from src.application.services.chat_graphs import ChatGraphBuilder
from src.application.services.chat_retrieval_steps import ChatRetrievalSteps
from src.application.services.chat_state import ChatState, ChatTurn
from src.application.services.chat_summarizer_route import SummarizerTurn
from src.application.services.chat_turn_records import ChatTurnRecorder
from src.domain import (
    Assistant,
    AssistantId,
    AssistantRepository,
    AuditAction,
    AuthenticatedUser,
    ConversationId,
    ConversationRepository,
    MetricsRecorder,
    NoopMetrics,
    NoopTracer,
    TokenCounter,
    TokenUsage,
    Tracer,
    WorkflowEngine,
)

__all__ = [
    "DEFAULT_ANSWER_INSTRUCTION",
    "ChatWithAssistantInput",
    "ChatWithAssistantUseCase",
    "ConversationNotFoundError",
]


class ConversationNotFoundError(ValueError):
    pass


logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class ChatWithAssistantInput:
    user: AuthenticatedUser
    conversation_id: str
    question: str
    # Teto por pergunta: pede menos trechos que RERANK_TOP_N, nunca mais.
    top_k: int | None = None
    fallback_answer: str = (
        "Nao encontrei contexto suficiente nos documentos deste assistente "
        "para responder com seguranca."
    )


class ChatWithAssistantUseCase:
    """Grafo conversacional da SPEC-003.

    historico -> pergunta -> reescrita -> busca hibrida -> dispositivo citado
    -> reranking -> nota minima -> orcamento -> geracao -> validacao das
    citacoes -> gravacao. Sem trecho acima da nota minima, ou sem citacao
    valida, vale o fallback.

    SPEC-012: se a pergunta cita um artigo que a base tem, o contexto e o
    artigo inteiro, em ordem; reranking e nota minima nao se aplicam a ele.

    SPEC-013: com ``runtime_resolver``, cada pergunta usa a credencial, o modelo
    e os parametros de recuperacao do assistente (RN-40, RN-41); sem ele, os
    gateways e parametros injetados (testes e chamadas antigas). A configuracao
    da pergunta fica na instancia (no ``ChatTurn``, lido pelos nos): use uma
    instancia por pergunta (as rotas ja fazem isso) e consuma um ``start_stream``
    antes de iniciar outro.

    SPEC-021: os nos sao servicos de ``application/services/chat_*.py`` e os
    grafos sao montados pela porta ``WorkflowEngine`` do dominio.

    SPEC-004: a conversa precisa ser de quem pergunta (RN-24), o assistente
    precisa estar ao alcance dos seus grupos (RF-42) e a busca so devolve
    documentos que esses grupos podem ler (RF-43). Cada pergunta fica na
    auditoria com os documentos recuperados, sem texto algum (RF-45).
    """

    def __init__(
        self,
        *,
        assistant_repository: AssistantRepository,
        conversation_repository: ConversationRepository,
        context_retriever: ContextRetriever,
        answer_generator: GroundedAnswerGenerator,
        token_counter: TokenCounter,
        access_control: AccessControl,
        usage_governance: UsageGovernance | None = None,
        tracer: Tracer | None = None,
        metrics: MetricsRecorder | None = None,
        runtime_resolver: AssistantRuntimeResolver | None = None,
        summarizer: SummarizerChat | None = None,
        workflow_engine: WorkflowEngine,
    ) -> None:
        self._access = access_control
        self._runtime_resolver = runtime_resolver
        self._base_retriever = context_retriever
        self._base_answer_generator = answer_generator
        self._tracer = tracer or NoopTracer()
        self._metrics = metrics or NoopMetrics()
        self._assistant_repository = assistant_repository
        self._conversation_repository = conversation_repository
        self._token_counter = token_counter
        # SPEC-021: a configuracao da pergunta e o progresso ficam no turno,
        # lido pelos nos; os grafos sao montados pela porta do dominio (RNF-43).
        self._turn = ChatTurn(retriever=context_retriever, answer_generator=answer_generator)
        self._records = ChatTurnRecorder(
            access_control=access_control,
            usage_governance=usage_governance,
            metrics=self._metrics,
            turn=self._turn,
        )
        self._retrieval = ChatRetrievalSteps(
            conversation_repository=conversation_repository,
            token_counter=token_counter,
            turn=self._turn,
        )
        self._answer = ChatAnswerSteps(
            conversation_repository=conversation_repository,
            token_counter=token_counter,
            access_control=access_control,
            metrics=self._metrics,
            turn=self._turn,
        )
        self._summarizer_turn = SummarizerTurn(
            summarizer=summarizer,
            retrieval=self._retrieval,
            answer=self._answer,
            records=self._records,
            turn=self._turn,
        )
        graphs = ChatGraphBuilder(workflow_engine, self._tracer, self._retrieval, self._answer).build()
        self._graph, self._prepare_graph, self._finalize_graph = (
            graphs.full,
            graphs.prepare,
            graphs.finalize,
        )

    @property
    def _retriever(self) -> ContextRetriever:
        return self._turn.retriever

    def execute(self, data: ChatWithAssistantInput) -> ChatTurnResult:
        initial_state = self._start(data)
        if _answers_directly(initial_state):
            return self._summarizer_turn.finish(initial_state, mode="sync")
        with self._tracer.span("chat.turn", _turn_attributes(initial_state, "sync")):
            try:
                final_state = self._graph.invoke(initial_state)
            except Exception as exc:
                self._records.finish_failure(initial_state, exc, mode="sync")
                raise
        return self._records.finish_success(final_state, mode="sync")

    def start_stream(self, data: ChatWithAssistantInput) -> Iterator[ChatStreamEvent]:
        """RF-58: valida ja (404, 403, 429) e devolve os eventos da resposta.

        O texto chega em partes; a validacao das citacoes (RN-18) ocorre ao
        final e, se reprovar, um evento ``replace`` troca o texto pelo
        fallback. O ultimo evento e ``done``, com as citacoes.
        """
        initial_state = self._start(data)
        if _answers_directly(initial_state):
            return self._direct_events(initial_state)
        return self._stream_events(initial_state)

    def _start(self, data: ChatWithAssistantInput) -> ChatState:
        question = data.question.strip()
        if not question:
            raise ValueError("question must not be empty.")

        conversation_id = ConversationId(data.conversation_id)
        conversation = self._conversation_repository.get_by_id(conversation_id)
        if conversation is None or not self._access.owns_conversation(
            data.user, conversation.owner_user_id
        ):
            raise ConversationNotFoundError("conversation not found.")
        self._access.require_assistant_access(
            data.user, conversation.assistant_id, AuditAction.CHAT_QUESTION
        )
        assistant = self._assistant_repository.get_by_id(conversation.assistant_id)
        plan = self._summarizer_turn.plan(assistant, conversation_id, question)
        # SPEC-018 (RN-65): finalidade, progresso e resumo gravado nao contam.
        if plan is None or plan.counts_as_question:
            self._records.check_usage_limit(data.user, conversation_id, conversation.assistant_id)
            self._apply_runtime(assistant)
        else:
            # RNF-37/RNF-38: finalidade, progresso e resumo gravado nao chamam o
            # LLM; nao ha credencial a decifrar nem modelo a resolver.
            self._apply_runtime(None)

        # Trechos ja ranqueados e tokens ja gastos: se a pergunta falhar
        # depois, a auditoria e o consumo ainda registram o que houve (C9).
        self._turn.reset_progress()
        state = self._initial_state(data, conversation_id, conversation.assistant_id, question, assistant)
        state["summarizer_plan"] = plan
        state["personal_scope"] = plan.personal_scope if plan else None
        return state

    def _direct_events(self, state: ChatState) -> Iterator[ChatStreamEvent]:
        result = self._summarizer_turn.finish(state, mode="stream")
        yield ChatStreamEvent(kind="delta", text=result.assistant_message.content)
        yield ChatStreamEvent(kind="done", result=result)

    def _apply_runtime(self, assistant: Assistant | None) -> None:
        """SPEC-013: configuracao do assistente para esta pergunta."""
        turn = self._turn
        turn.retriever = self._base_retriever
        turn.answer_generator = self._base_answer_generator
        turn.usage_model = None
        turn.usage_pricing = None
        if self._runtime_resolver is None or assistant is None:
            return
        with self._tracer.span("chat.resolve_runtime", {"assistant_id": assistant.id.value}) as span:
            runtime = self._runtime_resolver(assistant)
            for key, value in runtime.log_fields().items():
                span.set_attribute(key, value)
        turn.retriever = self._base_retriever.with_settings(runtime.retrieval)
        turn.answer_generator = GroundedAnswerGenerator(llm_gateway=runtime.llm_gateway)
        turn.usage_model = runtime.usage_model
        turn.usage_pricing = runtime.usage_pricing
        logger.info(
            "chat.runtime.resolved",
            extra={"assistant_id": assistant.id.value, **runtime.log_fields()},
        )

    def _stream_events(self, initial_state: ChatState) -> Iterator[ChatStreamEvent]:
        finished = False
        with self._tracer.span("chat.turn", _turn_attributes(initial_state, "stream")):
            try:
                state = self._prepare_graph.invoke(initial_state)
                streamed = ""
                if not state["fallback_used"]:
                    streamed, state = yield from self._stream_answer(state)
                state = self._finalize_graph.invoke(state)
                finished = True
            except GeneratorExit:
                # O cliente desconectou: a pergunta conta e o consumo fica.
                self._records.finish_failure(initial_state, None, mode="stream")
                raise
            except Exception as exc:
                self._records.finish_failure(initial_state, exc, mode="stream")
                raise
        if finished:
            result = self._records.finish_success(state, mode="stream")
            if state["answer"] != streamed.strip():
                yield ChatStreamEvent(kind="replace", text=state["answer"])
            yield ChatStreamEvent(kind="done", result=result)

    def _stream_answer(self, state: ChatState):
        """No ``generate_answer`` do grafo, executado fora dele para transmitir."""
        parts: list[str] = []
        usage = TokenUsage()
        started_at = time.perf_counter()
        with self._tracer.span("chat.generate_answer", {"graph.node": "generate_answer"}):
            for chunk in self._turn.answer_generator.generate_stream(
                question=state["question"],
                context_chunks=state["context_chunks"],
                history=state["conversation_history"],
                instruction=state["assistant_initial_prompt"],
                notice=state["context_notice"],
            ):
                if chunk.usage is not None:
                    usage = usage + chunk.usage
                    self._turn.usage_so_far = state["usage"] + usage
                if not chunk.text:
                    continue
                if not parts:
                    self._metrics.observe(
                        "nexus_chat_time_to_first_token_seconds",
                        time.perf_counter() - started_at,
                    )
                parts.append(chunk.text)
                yield ChatStreamEvent(kind="delta", text=chunk.text)
        streamed = "".join(parts)
        return streamed, {**state, "answer": streamed.strip(), "usage": state["usage"] + usage}

    def _initial_state(
        self,
        data: ChatWithAssistantInput,
        conversation_id: ConversationId,
        assistant_id: AssistantId,
        question: str,
        assistant: Assistant | None,
    ) -> ChatState:
        return {  # type: ignore[typeddict-item]
            "user": data.user,
            "conversation_id": conversation_id,
            "assistant_id": assistant_id,
            "question": question,
            "user_groups": data.user.groups,
            "top_n": self._top_n(data.top_k),
            "fallback_answer": data.fallback_answer,
            "assistant_initial_prompt": assistant.initial_prompt if assistant else None,
            "usage": TokenUsage(),
            "injection_flags": 0,
            "structural": None,
            "context_notice": None,
            "summarizer_plan": None,
            "personal_scope": None,
        }

    def _top_n(self, top_k: int | None) -> int:
        configured = self._turn.retriever.settings.top_n
        if top_k is None:
            return configured
        return max(min(top_k, configured), 1)


def _answers_directly(state: ChatState) -> bool:
    plan = state.get("summarizer_plan")
    return plan is not None and plan.answers_directly


def _turn_attributes(state: ChatState, mode: str) -> dict[str, str]:
    """Identificadores apenas; nunca a pergunta (RNF-25)."""
    return {
        "chat.mode": mode,
        "nexus.conversation_id": state["conversation_id"].value,
        "nexus.assistant_id": state["assistant_id"].value,
    }
