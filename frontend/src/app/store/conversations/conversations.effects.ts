import { inject } from "@angular/core";
import { Router } from "@angular/router";
import { Actions, createEffect, ofType } from "@ngrx/effects";
import { Action } from "@ngrx/store";
import {
  EMPTY,
  catchError,
  concat,
  defer,
  filter,
  map,
  mergeMap,
  of,
  switchMap,
  takeUntil,
  tap
} from "rxjs";

import { ConversationsApiService } from "../../core/services/conversations-api.service";
import { describeApiError } from "../../shared/documents/document-lifecycle";
import { describeChatError } from "../../shared/chat/chat-stream";
import { Conversation } from "../../shared/models/nexus.models";
import { chatStreamActions, interruptedChatActions, isTerminal } from "../chat-stream-flow";
import { conversationsActions } from "./conversations.actions";
import { assistantsActions } from "../assistants/assistants.actions";

function resolveError(error: unknown): string {
  return describeApiError(error);
}

/** SPEC-017: um envio por vez; o erro sai em portugues pelo ``code``. */
export const selectCreatedAssistantEffect = createEffect(
  (actions$ = inject(Actions)) =>
    actions$.pipe(
      ofType(assistantsActions.createAssistantSuccess),
      map(({ assistant }) => conversationsActions.selectAssistant({ assistantId: assistant.id }))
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
        conversationsActions.selectAssistant,
        conversationsActions.selectConversation,
        conversationsActions.createConversationSuccess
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
  (actions$ = inject(Actions), api = inject(ConversationsApiService)) =>
    actions$.pipe(
      ofType(conversationsActions.createConversation),
      switchMap(({ assistantId }) =>
        api.createConversation({ assistant_id: assistantId }).pipe(
          map((conversation) => conversationsActions.createConversationSuccess({ assistantId, conversation })),
          catchError((error) =>
            of(conversationsActions.createConversationFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const selectAssistantEffect = createEffect(
  (actions$ = inject(Actions)) =>
    actions$.pipe(
      ofType(conversationsActions.selectAssistant, conversationsActions.applyDefaultAssistant),
      map(({ assistantId }) => conversationsActions.loadAssistantConversations({ assistantId }))
    ),
  { functional: true }
);

export const loadAssistantConversationsEffect = createEffect(
  (actions$ = inject(Actions), api = inject(ConversationsApiService)) =>
    actions$.pipe(
      ofType(conversationsActions.loadAssistantConversations),
      switchMap(({ assistantId }) =>
        api.listAssistantConversations(assistantId).pipe(
          map((conversations) =>
            conversationsActions.loadAssistantConversationsSuccess({ assistantId, conversations })
          ),
          catchError((error) =>
            of(conversationsActions.loadAssistantConversationsFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const deleteConversationEffect = createEffect(
  (actions$ = inject(Actions), api = inject(ConversationsApiService)) =>
    actions$.pipe(
      ofType(conversationsActions.deleteConversation),
      switchMap(({ assistantId, conversationId }) =>
        api.deleteConversation(conversationId).pipe(
          map(() => conversationsActions.deleteConversationSuccess({ assistantId, conversationId })),
          catchError((error) =>
            of(conversationsActions.deleteConversationFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const loadConversationEffect = createEffect(
  (actions$ = inject(Actions), api = inject(ConversationsApiService)) =>
    actions$.pipe(
      ofType(conversationsActions.loadConversation),
      switchMap(({ conversationId }) =>
        api.getConversation(conversationId).pipe(
          map((detail) =>
            conversationsActions.loadConversationSuccess({
              conversationId,
              messages: detail.messages
            })
          ),
          catchError((error) =>
            of(conversationsActions.loadConversationFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

/** ``mergeMap``: varios arquivos selecionados de uma vez sao todos enviados. */
export const inferAssistantAndSendEffect = createEffect(
  (actions$ = inject(Actions), api = inject(ConversationsApiService)) =>
    actions$.pipe(
      ofType(conversationsActions.inferAssistantAndSend),
      switchMap(({ question, topK }) =>
        api.inferAssistant(question).pipe(
          mergeMap(({ assistant_id: assistantId }) => {
            if (!assistantId) {
              return of(
                conversationsActions.inferAssistantAndSendFailure({
                  error: "Nao foi possivel inferir um assistente para esta pergunta."
                })
              );
            }
            return of(
              conversationsActions.inferAssistantAndSendSuccess({
                assistantId,
                question,
                topK
              }),
              conversationsActions.selectAssistant({ assistantId }),
              conversationsActions.sendChatQuestion({
                assistantId,
                conversationId: null,
                question,
                topK
              })
            );
          }),
          catchError((error) =>
            of(conversationsActions.inferAssistantAndSendFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const sendChatQuestionEffect = createEffect(
  (actions$ = inject(Actions), api = inject(ConversationsApiService)) =>
    actions$.pipe(
      ofType(conversationsActions.sendChatQuestion),
      switchMap(({ assistantId, conversationId, question, topK }) => {
        // RF-58: a pergunta aparece ja; a resposta chega em partes.
        let terminal = false;
        let cancelled = false;
        let createdConversation: Conversation | null = null;
        const cancel$ = actions$.pipe(
          ofType(conversationsActions.cancelChatStream),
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
                  conversationsActions.createConversationSuccess({ assistantId, conversation })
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
          of(conversationsActions.chatStreamStarted({ conversationId, question })),
          answer.pipe(takeUntil(cancel$)),
          ending
        ).pipe(
          catchError((error) =>
            of(conversationsActions.sendChatQuestionFailure({ error: describeChatError(error) }))
          )
        );
      })
    ),
  { functional: true }
);

export const submitFeedbackEffect = createEffect(
  (actions$ = inject(Actions), api = inject(ConversationsApiService)) =>
    actions$.pipe(
      ofType(conversationsActions.submitFeedback),
      mergeMap(({ messageId, rating, comment }) =>
        api.submitFeedback(messageId, rating, comment).pipe(
          map((feedback) => conversationsActions.submitFeedbackSuccess({ feedback })),
          catchError((error) =>
            of(conversationsActions.submitFeedbackFailure({ messageId, error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

/** Baixa o JSONL dos itens validados; o arquivo vai para o conjunto de referencia. */
/** Ao terminar a reindexacao, a lista de documentos reflete a nova base. */
export const conversationsEffects = {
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
