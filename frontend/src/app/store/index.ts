/**
 * Nomes publicos da store (SPEC-022): cada fatia guarda as suas acoes e os
 * seus seletores, e as telas importam daqui; os seletores mantem os nomes
 * de antes da divisao.
 */
import { createSelector } from "@ngrx/store";

import { selectAdminLoading } from "./admin/admin.selectors";
import { selectAssistantsLoading } from "./assistants/assistants.selectors";
import { selectConversationsLoading } from "./conversations/conversations.selectors";
import { selectDocumentsLoading } from "./documents/documents.selectors";

export { adminActions } from "./admin/admin.actions";
export { assistantsActions } from "./assistants/assistants.actions";
export { conversationsActions } from "./conversations/conversations.actions";
export { documentsActions } from "./documents/documents.actions";
export { homeActions } from "./home/home.actions";
export { uiActions } from "./ui/ui.actions";

export { selectError, selectNotice } from "./ui/ui.selectors";
export {
  selectAssistants,
  selectCreateAssistantModalOpen,
  selectAvailableGroups
} from "./assistants/assistants.selectors";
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
export {
  selectActiveAssistantId,
  selectConversationsByAssistant,
  selectCurrentConversationId,
  selectCurrentMessages,
  selectCurrentCitationsByMessage,
  selectActiveAssistantConversations,
  selectInferAssistantError,
  selectCurrentChatStream,
  selectFeedbackByMessage
} from "./conversations/conversations.selectors";

/** Carregamento de todas as acoes; cada fatia guarda o seu (SPEC-022). */
export const selectLoadingState = createSelector(
  selectConversationsLoading,
  selectAdminLoading,
  selectDocumentsLoading,
  selectAssistantsLoading,
  (conversations, admin, documents, assistants) => ({ ...conversations, ...admin, ...documents, ...assistants })
);
