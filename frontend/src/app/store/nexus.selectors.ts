import { createFeatureSelector, createSelector } from "@ngrx/store";

import { Citation } from "../shared/models/nexus.models";
import { selectAdminLoading } from "./admin/admin.selectors";
import { selectDocumentsLoading } from "./documents/documents.selectors";
import { NexusState, nexusFeatureKey } from "./nexus.reducer";

/** SPEC-022: o erro e o aviso gerais moram na fatia ``ui``; os nomes continuam aqui. */
export { selectError, selectNotice } from "./ui/ui.selectors";
export {
  selectDocuments,
  selectActiveDocumentAccess,
  selectActiveIndexStatus
} from "./documents/documents.selectors";
export {
  selectArchivedConversations,
  selectArchivedConversationDetail,
  selectAuditEvents,
  selectCuratorFeedback,
  selectUsageReport,
  selectUsageLimits
} from "./admin/admin.selectors";
export { selectHomeAssistantsDialog, selectHomeCards } from "./home/home.selectors";

export const selectNexusState = createFeatureSelector<NexusState>(nexusFeatureKey);

export const selectAssistants = createSelector(
  selectNexusState,
  (state) => state.assistants
);

export const selectActiveAssistantId = createSelector(
  selectNexusState,
  (state) => state.activeAssistantId
);

export const selectConversationsByAssistant = createSelector(
  selectNexusState,
  (state) => state.conversationHistoryByAssistant
);

export const selectCurrentConversationId = createSelector(
  selectNexusState,
  (state) => state.currentConversationId
);

export const selectCurrentMessages = createSelector(selectNexusState, (state) => {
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

export const selectActiveAssistantConversations = createSelector(selectNexusState, (state) => {
  if (!state.activeAssistantId) {
    return [];
  }
  return state.conversationHistoryByAssistant[state.activeAssistantId] ?? [];
});

export const selectCreateAssistantModalOpen = createSelector(
  selectNexusState,
  (state) => state.createAssistantModalOpen
);

export const selectInferAssistantError = createSelector(
  selectNexusState,
  (state) => state.inferAssistantError
);


/** Carregamento de todas as acoes; cada fatia guarda o seu (SPEC-022). */
export const selectLoadingState = createSelector(
  selectNexusState,
  selectAdminLoading,
  selectDocumentsLoading,
  (state, admin, documents) => ({ ...state.loading, ...admin, ...documents })
);

/** Documentos do assistente ativo com a restricao por grupo (RF-43). */
export const selectAvailableGroups = createSelector(
  selectNexusState,
  (state) => state.availableGroups
);

/** Resposta em streaming da conversa atual (ou de uma conversa nova). */
export const selectCurrentChatStream = createSelector(selectNexusState, (state) => {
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
  selectNexusState,
  (state) => state.feedbackByMessage
);
