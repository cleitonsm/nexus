import { createFeatureSelector, createSelector } from "@ngrx/store";

import { Citation } from "../../shared/models/nexus.models";
import { ConversationsState, conversationsFeatureKey } from "./conversations.reducer";

export const selectConversationsState = createFeatureSelector<ConversationsState>(conversationsFeatureKey);

/** Carregamento das acoes da fatia; ``selectLoadingState`` junta todas. */
export const selectConversationsLoading = createSelector(selectConversationsState, (state) => state.loading);

export const selectActiveAssistantId = createSelector(
  selectConversationsState,
  (state) => state.activeAssistantId
);

export const selectConversationsByAssistant = createSelector(
  selectConversationsState,
  (state) => state.conversationHistoryByAssistant
);

export const selectCurrentConversationId = createSelector(
  selectConversationsState,
  (state) => state.currentConversationId
);

export const selectCurrentMessages = createSelector(selectConversationsState, (state) => {
  if (!state.currentConversationId) {
    return [];
  }
  return state.messagesByConversation[state.currentConversationId] ?? [];
});

/** Fontes de cada resposta da conversa atual, por id da mensagem (RF-38). */
export const selectCurrentCitationsByMessage = createSelector(
  selectCurrentMessages,
  (messages): Record<string, Citation[]> =>
    Object.fromEntries(
      messages
        .filter((message) => (message.citations?.length ?? 0) > 0)
        .map((message) => [
          message.id,
          [...(message.citations ?? [])].sort((left, right) => left.number - right.number)
        ])
    )
);

export const selectActiveAssistantConversations = createSelector(selectConversationsState, (state) => {
  if (!state.activeAssistantId) {
    return [];
  }
  return state.conversationHistoryByAssistant[state.activeAssistantId] ?? [];
});

export const selectInferAssistantError = createSelector(
  selectConversationsState,
  (state) => state.inferAssistantError
);

/** Documentos do assistente ativo com a restricao por grupo (RF-43). */
/** Resposta em streaming da conversa atual (ou de uma conversa nova). */
export const selectCurrentChatStream = createSelector(selectConversationsState, (state) => {
  const stream = state.chatStream;
  if (!stream) {
    return null;
  }
  if (stream.conversationId && stream.conversationId !== state.currentConversationId) {
    return null;
  }
  return stream;
});

export const selectFeedbackByMessage = createSelector(
  selectConversationsState,
  (state) => state.feedbackByMessage
);
