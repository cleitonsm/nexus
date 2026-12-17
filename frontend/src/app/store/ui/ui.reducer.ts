import { createReducer, on } from "@ngrx/store";

import { nexusActions } from "../nexus.actions";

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
  on(nexusActions.clearError, () => initialUiState),
  on(
    nexusActions.loadAssistants,
    nexusActions.createAssistant,
    nexusActions.updateAssistant,
    nexusActions.deleteAssistant,
    nexusActions.createConversation,
    nexusActions.loadAssistantConversations,
    nexusActions.deleteConversation,
    nexusActions.uploadDocument,
    nexusActions.sendChatQuestion,
    nexusActions.inferAssistantAndSend,
    nexusActions.loadCuratorFeedback,
    nexusActions.exportFeedback,
    nexusActions.loadUsageReport,
    nexusActions.setAssistantGroups,
    nexusActions.setDocumentGroups,
    nexusActions.deleteDocument,
    nexusActions.replaceDocument,
    nexusActions.reprocessDocument,
    nexusActions.startReindex,
    nexusActions.loadArchivedConversations,
    nexusActions.openArchivedConversation,
    nexusActions.deleteArchivedConversation,
    nexusActions.loadAuditEvents,
    clearsError
  ),
  // A consulta periodica nao apaga um erro sendo exibido.
  on(nexusActions.loadDocumentAccess, (state, { background }) => (background ? state : clearsError(state))),
  on(nexusActions.reviewFeedback, nexusActions.saveUsageLimits, () => initialUiState),
  on(
    nexusActions.loadAssistantsFailure,
    nexusActions.createAssistantFailure,
    nexusActions.updateAssistantFailure,
    nexusActions.deleteAssistantFailure,
    nexusActions.createConversationFailure,
    nexusActions.loadAssistantConversationsFailure,
    nexusActions.deleteConversationFailure,
    nexusActions.loadConversationFailure,
    nexusActions.uploadDocumentFailure,
    nexusActions.sendChatQuestionFailure,
    nexusActions.loadCuratorFeedbackFailure,
    nexusActions.reviewFeedbackFailure,
    nexusActions.exportFeedbackFailure,
    nexusActions.loadUsageReportFailure,
    nexusActions.loadUsageLimitsFailure,
    nexusActions.saveUsageLimitsFailure,
    nexusActions.setAssistantGroupsFailure,
    nexusActions.loadDocumentAccessFailure,
    nexusActions.setDocumentGroupsFailure,
    nexusActions.deleteDocumentFailure,
    nexusActions.replaceDocumentFailure,
    nexusActions.reprocessDocumentFailure,
    nexusActions.loadIndexStatusFailure,
    nexusActions.startReindexFailure,
    nexusActions.loadArchivedConversationsFailure,
    nexusActions.openArchivedConversationFailure,
    nexusActions.deleteArchivedConversationFailure,
    nexusActions.loadAuditEventsFailure,
    showsError
  ),
  on(nexusActions.reviewFeedbackSuccess, (state, { feedback }) => ({
    ...state,
    notice:
      feedback.status === "validado"
        ? "Avaliação validada: entra no conjunto de referência na próxima exportação."
        : "Avaliação descartada."
  })),
  on(nexusActions.saveUsageLimitsSuccess, (state) => ({
    ...state,
    notice: "Limites gravados; valem a partir da próxima pergunta."
  }))
);
