import { inject } from "@angular/core";
import { Router } from "@angular/router";
import { Actions, createEffect, ofType } from "@ngrx/effects";
import { Action, Store } from "@ngrx/store";
import {
  EMPTY,
  catchError,
  concat,
  defer,
  exhaustMap,
  filter,
  map,
  mergeMap,
  of,
  scan,
  switchMap,
  takeUntil,
  tap,
  timer,
  withLatestFrom
} from "rxjs";

import { NexusApiService } from "../core/services/nexus-api.service";
import {
  DOCUMENT_POLL_INTERVAL_MS,
  describeApiError,
  hasDocumentsInProgress
} from "../shared/documents/document-lifecycle";
import { describeProfileError } from "../shared/assistants/assistant-profile";
import { describeChatError } from "../shared/chat/chat-stream";
import { INDEX_POLL_INTERVAL_MS, isReindexRunning } from "../shared/documents/index-status";
import { Conversation } from "../shared/models/nexus.models";
import { chatStreamActions, interruptedChatActions, isTerminal } from "./chat-stream-flow";
import { nexusActions } from "./nexus.actions";
import { selectActiveAssistantId, selectCurrentConversationId } from "./nexus.selectors";
import { documentsActions } from "./documents/documents.actions";
import { assistantsActions } from "./assistants/assistants.actions";

function resolveError(error: unknown): string {
  return describeApiError(error);
}

/** SPEC-017: um envio por vez; o erro sai em portugues pelo ``code``. */
export const selectCreatedAssistantEffect = createEffect(
  (actions$ = inject(Actions)) =>
    actions$.pipe(
      ofType(assistantsActions.createAssistantSuccess),
      map(({ assistant }) => nexusActions.selectAssistant({ assistantId: assistant.id }))
    ),
  { functional: true }
);

/**
 * SPEC-010 (RF-77, D4): selecionar um assistente, uma conversa recente ou criar
 * uma conversa leva ao chat a partir de qualquer tela. Fica no efeito para valer
 * tambem quando a acao vem de outro fluxo (por exemplo, a inferencia do assistente).
 */
export const navigateToChatEffect = createEffect(
  (actions$ = inject(Actions), router = inject(Router)) =>
    actions$.pipe(
      ofType(
        nexusActions.selectAssistant,
        nexusActions.selectConversation,
        nexusActions.createConversationSuccess
      ),
      filter(() => !isChatUrl(router.url)),
      tap(() => void router.navigateByUrl("/chat"))
    ),
  { functional: true, dispatch: false }
);

function isChatUrl(url: string): boolean {
  const path = url.split(/[?#]/)[0];
  return path === "/chat" || path.startsWith("/chat/");
}

export const createConversationEffect = createEffect(
  (actions$ = inject(Actions), api = inject(NexusApiService)) =>
    actions$.pipe(
      ofType(nexusActions.createConversation),
      switchMap(({ assistantId }) =>
        api.createConversation({ assistant_id: assistantId }).pipe(
          map((conversation) => nexusActions.createConversationSuccess({ assistantId, conversation })),
          catchError((error) =>
            of(nexusActions.createConversationFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const selectAssistantEffect = createEffect(
  (actions$ = inject(Actions)) =>
    actions$.pipe(
      ofType(nexusActions.selectAssistant, nexusActions.applyDefaultAssistant),
      map(({ assistantId }) => nexusActions.loadAssistantConversations({ assistantId }))
    ),
  { functional: true }
);

export const loadAssistantConversationsEffect = createEffect(
  (actions$ = inject(Actions), api = inject(NexusApiService)) =>
    actions$.pipe(
      ofType(nexusActions.loadAssistantConversations),
      switchMap(({ assistantId }) =>
        api.listAssistantConversations(assistantId).pipe(
          map((conversations) =>
            nexusActions.loadAssistantConversationsSuccess({ assistantId, conversations })
          ),
          catchError((error) =>
            of(nexusActions.loadAssistantConversationsFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const deleteConversationEffect = createEffect(
  (actions$ = inject(Actions), api = inject(NexusApiService)) =>
    actions$.pipe(
      ofType(nexusActions.deleteConversation),
      switchMap(({ assistantId, conversationId }) =>
        api.deleteConversation(conversationId).pipe(
          map(() => nexusActions.deleteConversationSuccess({ assistantId, conversationId })),
          catchError((error) =>
            of(nexusActions.deleteConversationFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const loadConversationEffect = createEffect(
  (actions$ = inject(Actions), api = inject(NexusApiService)) =>
    actions$.pipe(
      ofType(nexusActions.loadConversation),
      switchMap(({ conversationId }) =>
        api.getConversation(conversationId).pipe(
          map((detail) =>
            nexusActions.loadConversationSuccess({
              conversationId,
              messages: detail.messages
            })
          ),
          catchError((error) =>
            of(nexusActions.loadConversationFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

/** ``mergeMap``: varios arquivos selecionados de uma vez sao todos enviados. */
export const inferAssistantAndSendEffect = createEffect(
  (actions$ = inject(Actions), api = inject(NexusApiService)) =>
    actions$.pipe(
      ofType(nexusActions.inferAssistantAndSend),
      switchMap(({ question, topK }) =>
        api.inferAssistant(question).pipe(
          mergeMap(({ assistant_id: assistantId }) => {
            if (!assistantId) {
              return of(
                nexusActions.inferAssistantAndSendFailure({
                  error: "Nao foi possivel inferir um assistente para esta pergunta."
                })
              );
            }
            return of(
              nexusActions.inferAssistantAndSendSuccess({
                assistantId,
                question,
                topK
              }),
              nexusActions.selectAssistant({ assistantId }),
              nexusActions.sendChatQuestion({
                assistantId,
                conversationId: null,
                question,
                topK
              })
            );
          }),
          catchError((error) =>
            of(nexusActions.inferAssistantAndSendFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const sendChatQuestionEffect = createEffect(
  (actions$ = inject(Actions), api = inject(NexusApiService)) =>
    actions$.pipe(
      ofType(nexusActions.sendChatQuestion),
      switchMap(({ assistantId, conversationId, question, topK }) => {
        // RF-58: a pergunta aparece ja; a resposta chega em partes.
        let terminal = false;
        let cancelled = false;
        let createdConversation: Conversation | null = null;
        const cancel$ = actions$.pipe(
          ofType(nexusActions.cancelChatStream),
          tap(() => (cancelled = true))
        );
        const stream = (targetConversationId: string, onDone: Action[] = []) =>
          api.streamChatMessage(targetConversationId, { question, top_k: topK }).pipe(
            tap((event) => (terminal = terminal || isTerminal(event))),
            mergeMap((event) => chatStreamActions(event, onDone))
          );
        const answer = conversationId
          ? stream(conversationId)
          : api.createConversation({ assistant_id: assistantId }).pipe(
              tap((conversation) => (createdConversation = conversation)),
              // A conversa nova so vira a atual com a resposta pronta, para
              // que a recarga das mensagens nao duplique a pergunta exibida.
              mergeMap((conversation) =>
                stream(conversation.id, [
                  nexusActions.createConversationSuccess({ assistantId, conversation })
                ])
              )
            );
        // D13: sem evento final (parada ou conexao encerrada), o chat nao
        // fica esperando para sempre.
        const ending = defer(() =>
          terminal
            ? EMPTY
            : of(
                ...interruptedChatActions({
                  cancelled,
                  conversationId,
                  assistantId,
                  createdConversation
                })
              )
        );
        return concat(
          of(nexusActions.chatStreamStarted({ conversationId, question })),
          answer.pipe(takeUntil(cancel$)),
          ending
        ).pipe(
          catchError((error) =>
            of(nexusActions.sendChatQuestionFailure({ error: describeChatError(error) }))
          )
        );
      })
    ),
  { functional: true }
);

export const submitFeedbackEffect = createEffect(
  (actions$ = inject(Actions), api = inject(NexusApiService)) =>
    actions$.pipe(
      ofType(nexusActions.submitFeedback),
      mergeMap(({ messageId, rating, comment }) =>
        api.submitFeedback(messageId, rating, comment).pipe(
          map((feedback) => nexusActions.submitFeedbackSuccess({ feedback })),
          catchError((error) =>
            of(nexusActions.submitFeedbackFailure({ messageId, error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

/** Baixa o JSONL dos itens validados; o arquivo vai para o conjunto de referencia. */
/** Ao terminar a reindexacao, a lista de documentos reflete a nova base. */
export const nexusEffects = {
  selectCreatedAssistantEffect,
  selectAssistantEffect,
  navigateToChatEffect,
  createConversationEffect,
  loadAssistantConversationsEffect,
  deleteConversationEffect,
  loadConversationEffect,
  inferAssistantAndSendEffect,
  sendChatQuestionEffect,
  submitFeedbackEffect
};
