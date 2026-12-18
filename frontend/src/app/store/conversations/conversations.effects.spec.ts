/**
 * FE-02: effects com os colaboradores simulados.
 *
 * Os effects funcionais recebem ``Actions``, a API e o ``Store`` como
 * parametros, entao rodam sem TestBed. Os timers usam o relogio falso do Vitest.
 */
import { Actions } from "@ngrx/effects";
import { Router } from "@angular/router";
import { Store } from "@ngrx/store";
import {
  Observable,
  Subject,
  of,
  throwError
} from "rxjs";
import {
  describe,
  expect,
  it,
  vi
} from "vitest";

import { ConversationsApiService } from "../../core/services/conversations-api.service";
import {
  ChatResponse,
  ChatStreamEvent,
  Conversation,
  DocumentAccess
} from "../../shared/models/nexus.models";
import { INTERRUPTED_ANSWER } from "../chat-stream-flow";
import { conversationsActions } from "./conversations.actions";
import { navigateToChatEffect, sendChatQuestionEffect, submitFeedbackEffect } from "./conversations.effects";
import { assistantsActions } from "../assistants/assistants.actions";

function documentAccess(overrides: Partial<DocumentAccess> = {}): DocumentAccess {
  return {
    id: "d1",
    assistant_id: "a1",
    source_name: "ferias.md",
    created_at: "2026-10-14T10:00:00Z",
    chunk_count: 0,
    groups: [],
    status: "pendente",
    version: 1,
    failure_reason: null,
    size_bytes: 10,
    replaces_document_id: null,
    content_hash: "h",
    has_original: true,
    ...overrides
  };
}

function collect<T>(source: Observable<T>): T[] {
  const received: T[] = [];
  source.subscribe((value) => received.push(value));
  return received;
}

function actionsOf(stream: Subject<unknown>): Actions {
  return new Actions(stream as Observable<never>);
}

function api(overrides: Record<string, unknown>): ConversationsApiService {
  return overrides as unknown as ConversationsApiService;
}

function storeWithActive(assistantId: string | null): Store {
  const conversations = { activeAssistantId: assistantId };
  return {
    select: (selector: (state: unknown) => unknown) => of(selector({ conversations }))
  } as unknown as Store;
}

describe("submitFeedbackEffect", () => {
  it("devolve sucesso com o feedback gravado", () => {
    const stream = new Subject<unknown>();
    const feedback = { id: "f1", message_id: "m1", rating: "util" };
    const received = collect(
      submitFeedbackEffect(actionsOf(stream), api({ submitFeedback: () => of(feedback) }))
    );
    stream.next(conversationsActions.submitFeedback({ messageId: "m1", rating: "util", comment: null }));
    expect(received[0].type).toBe(conversationsActions.submitFeedbackSuccess.type);
  });

  it("devolve a falha com o id da mensagem para a tela mostrar o erro no lugar certo", () => {
    const stream = new Subject<unknown>();
    const received = collect(
      submitFeedbackEffect(
        actionsOf(stream),
        api({ submitFeedback: () => throwError(() => ({ error: { detail: "Sem acesso." } })) })
      )
    );
    stream.next(conversationsActions.submitFeedback({ messageId: "m7", rating: "nao_util", comment: "x" }));
    expect(received).toEqual([
      conversationsActions.submitFeedbackFailure({ messageId: "m7", error: "Sem acesso." })
    ]);
  });
});

describe("sendChatQuestionEffect (RF-58, D13)", () => {
  const conversation: Conversation = {
    id: "c1",
    assistant_id: "a1",
    name: null,
    created_at: "2026-10-14T10:00:00Z",
    updated_at: "2026-10-14T10:00:00Z",
    message_count: 0
  };

  const response = {
    conversation_id: "c1",
    assistant_id: "a1",
    user_message: { id: "u", conversation_id: "c1", role: "user", content: "?", created_at: "" },
    assistant_message: { id: "m", conversation_id: "c1", role: "assistant", content: "ok [1]", created_at: "" },
    used_context_chunks: 1,
    fallback_used: false,
    citations: [],
    rewritten_query: ""
  } as ChatResponse;

  function send(events: Observable<ChatStreamEvent>, conversationId: string | null = "c1") {
    const stream = new Subject<unknown>();
    const received = collect(
      sendChatQuestionEffect(
        actionsOf(stream),
        api({
          streamChatMessage: () => events,
          createConversation: () => of(conversation)
        })
      )
    );
    stream.next(
      conversationsActions.sendChatQuestion({ assistantId: "a1", conversationId, question: "?", topK: 5 })
    );
    return { received, stream };
  }

  it("mostra a pergunta, transmite os trechos e termina com a resposta", () => {
    const { received } = send(
      of<ChatStreamEvent>(
        { kind: "delta", text: "ok " },
        { kind: "delta", text: "[1]" },
        { kind: "done", response }
      )
    );
    expect(received.map((action) => action.type)).toEqual([
      conversationsActions.chatStreamStarted.type,
      conversationsActions.chatStreamDelta.type,
      conversationsActions.chatStreamDelta.type,
      conversationsActions.sendChatQuestionSuccess.type
    ]);
  });

  it("cria a conversa quando nao ha uma e a torna atual so com a resposta pronta", () => {
    const { received } = send(of<ChatStreamEvent>({ kind: "done", response }), null);
    const types = received.map((action) => action.type);
    expect(types.indexOf(conversationsActions.createConversationSuccess.type)).toBeLessThan(
      types.indexOf(conversationsActions.sendChatQuestionSuccess.type)
    );
  });

  it("evento de erro (429, por exemplo) vira falha com a mensagem da API", () => {
    const { received } = send(
      of<ChatStreamEvent>({ kind: "error", status: 429, detail: "Limite de uso atingido." })
    );
    expect(received.at(-1)).toEqual(conversationsActions.sendChatQuestionFailure({ error: "Limite de uso atingido." }));
  });

  it("fim da conexao sem evento final recarrega a conversa e avisa o usuario", () => {
    const { received } = send(of<ChatStreamEvent>({ kind: "delta", text: "par" }));
    expect(received.slice(-2)).toEqual([
      conversationsActions.sendChatQuestionFailure({ error: INTERRUPTED_ANSWER }),
      conversationsActions.loadConversation({ conversationId: "c1" })
    ]);
  });

  it("parar a resposta cancela sem mostrar erro", () => {
    const events = new Subject<ChatStreamEvent>();
    const { received, stream } = send(events.asObservable());
    events.next({ kind: "delta", text: "par" });
    stream.next(conversationsActions.cancelChatStream());
    expect(received.map((action) => action.type)).toContain(conversationsActions.chatStreamCancelled.type);
    expect(received.map((action) => action.type)).not.toContain(
      conversationsActions.sendChatQuestionFailure.type
    );
  });

  it("falha de rede vira mensagem de erro do chat", () => {
    const { received } = send(throwError(() => ({ error: { detail: "Sem conexão." } })));
    expect(received.at(-1)!.type).toBe(conversationsActions.sendChatQuestionFailure.type);
  });
});

/** CT-80 (SPEC-010, RF-77): selecionar assistente, conversa ou nova conversa leva ao chat. */
describe("navigateToChatEffect", () => {
  function router(url: string) {
    const navigateByUrl = vi.fn(() => Promise.resolve(true));
    return { fake: { url, navigateByUrl } as unknown as Router, navigateByUrl };
  }

  const conversation = { id: "c1" } as Conversation;
  const triggers = [
    conversationsActions.selectAssistant({ assistantId: "a1" }),
    conversationsActions.selectConversation({ conversationId: "c1" }),
    conversationsActions.createConversationSuccess({ assistantId: "a1", conversation })
  ];

  it.each(triggers.map((action) => [action.type, action]))(
    "navigates to /chat on %s from another screen",
    (_type, action) => {
      const actions = new Subject<unknown>();
      const { fake, navigateByUrl } = router("/admin/audit");
      collect(navigateToChatEffect(actionsOf(actions), fake));

      actions.next(action);

      expect(navigateByUrl).toHaveBeenCalledWith("/chat");
    }
  );

  it("does not navigate when the chat is already open", () => {
    const actions = new Subject<unknown>();
    const { fake, navigateByUrl } = router("/chat");
    collect(navigateToChatEffect(actionsOf(actions), fake));

    triggers.forEach((action) => actions.next(action));

    expect(navigateByUrl).not.toHaveBeenCalled();
  });

  it("ignores unrelated actions", () => {
    const actions = new Subject<unknown>();
    const { fake, navigateByUrl } = router("/feedback");
    collect(navigateToChatEffect(actionsOf(actions), fake));

    actions.next(assistantsActions.loadAssistants());
    // SPEC-016 (D5): aplicar o padrao no carregamento nao tira o usuario da tela.
    actions.next(conversationsActions.applyDefaultAssistant({ assistantId: "a1" }));

    expect(navigateByUrl).not.toHaveBeenCalled();
  });
});
