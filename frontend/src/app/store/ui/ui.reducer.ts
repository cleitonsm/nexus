import { createReducer, on } from "@ngrx/store";

import { conversationsActions } from "../conversations/conversations.actions";
import { adminActions } from "../admin/admin.actions";
import { documentsActions } from "../documents/documents.actions";
import { assistantsActions } from "../assistants/assistants.actions";
import { uiActions } from "./ui.actions";

/**
 * Mensagens gerais das telas (SPEC-022): o erro e o aviso que todas as telas
 * mostram. Ficam numa fatia propria porque o inicio de uma acao de qualquer
 * assunto apaga o erro de outra, e ``clearError`` apaga os dois; dividir o
 * erro por fatia deixaria um erro antigo na tela. Erros locais (acesso
 * rapido, inferencia, feedback de uma mensagem) continuam na fatia dona.
 */
export const uiFeatureKey = "ui";

export interface UiState {
  error: string | null;
  /** Aviso de sucesso das telas administrativas (ex.: limites gravados). */
  notice: string | null;
}

export const initialUiState: UiState = { error: null, notice: null };

const clearsError = (state: UiState): UiState => ({ ...state, error: null });
const showsError = (state: UiState, { error }: { error: string }): UiState => ({ ...state, error });

export const uiReducer = createReducer(
  initialUiState,
  on(uiActions.clearError, () => initialUiState),
  on(
    assistantsActions.loadAssistants,
    assistantsActions.createAssistant,
    assistantsActions.updateAssistant,
    assistantsActions.deleteAssistant,
    conversationsActions.createConversation,
    conversationsActions.loadAssistantConversations,
    conversationsActions.deleteConversation,
    documentsActions.uploadDocument,
    conversationsActions.sendChatQuestion,
    conversationsActions.inferAssistantAndSend,
    adminActions.loadCuratorFeedback,
    adminActions.exportFeedback,
    adminActions.loadUsageReport,
    assistantsActions.setAssistantGroups,
    documentsActions.setDocumentGroups,
    documentsActions.deleteDocument,
    documentsActions.replaceDocument,
    documentsActions.reprocessDocument,
    documentsActions.startReindex,
    adminActions.loadArchivedConversations,
    adminActions.openArchivedConversation,
    adminActions.deleteArchivedConversation,
    adminActions.loadAuditEvents,
    clearsError
  ),
  // A consulta periodica nao apaga um erro sendo exibido.
  on(documentsActions.loadDocumentAccess, (state, { background }) => (background ? state : clearsError(state))),
  on(adminActions.reviewFeedback, adminActions.saveUsageLimits, () => initialUiState),
  on(
    assistantsActions.loadAssistantsFailure,
    assistantsActions.createAssistantFailure,
    assistantsActions.updateAssistantFailure,
    assistantsActions.deleteAssistantFailure,
    conversationsActions.createConversationFailure,
    conversationsActions.loadAssistantConversationsFailure,
    conversationsActions.deleteConversationFailure,
    conversationsActions.loadConversationFailure,
    documentsActions.uploadDocumentFailure,
    conversationsActions.sendChatQuestionFailure,
    adminActions.loadCuratorFeedbackFailure,
    adminActions.reviewFeedbackFailure,
    adminActions.exportFeedbackFailure,
    adminActions.loadUsageReportFailure,
    adminActions.loadUsageLimitsFailure,
    adminActions.saveUsageLimitsFailure,
    assistantsActions.setAssistantGroupsFailure,
    documentsActions.loadDocumentAccessFailure,
    documentsActions.setDocumentGroupsFailure,
    documentsActions.deleteDocumentFailure,
    documentsActions.replaceDocumentFailure,
    documentsActions.reprocessDocumentFailure,
    documentsActions.loadIndexStatusFailure,
    documentsActions.startReindexFailure,
    adminActions.loadArchivedConversationsFailure,
    adminActions.openArchivedConversationFailure,
    adminActions.deleteArchivedConversationFailure,
    adminActions.loadAuditEventsFailure,
    showsError
  ),
  on(adminActions.reviewFeedbackSuccess, (state, { feedback }) => ({
    ...state,
    notice:
      feedback.status === "validado"
        ? "Avaliação validada: entra no conjunto de referência na próxima exportação."
        : "Avaliação descartada."
  })),
  on(adminActions.saveUsageLimitsSuccess, (state) => ({
    ...state,
    notice: "Limites gravados; valem a partir da próxima pergunta."
  }))
);
