import { createFeatureSelector, createSelector } from "@ngrx/store";

import type { ConversationsState } from "../conversations/conversations.reducer";
import { DocumentsState, documentsFeatureKey } from "./documents.reducer";

export const selectDocumentsState = createFeatureSelector<DocumentsState>(documentsFeatureKey);

/** Carregamento das acoes da fatia; ``selectLoadingState`` junta todas. */
export const selectDocumentsLoading = createSelector(selectDocumentsState, (state) => state.loading);

export const selectDocuments = createSelector(selectDocumentsState, (state) => state.documents);

// O assistente ativo e lido direto da fatia, sem importar store/index
// (que reexporta este arquivo).
const selectActiveAssistantId = createSelector(
  createFeatureSelector<ConversationsState>("conversations"),
  (state) => state.activeAssistantId
);

/** Documentos do assistente ativo com a restricao por grupo (RF-43). */
export const selectActiveDocumentAccess = createSelector(
  selectActiveAssistantId,
  selectDocumentsState,
  (activeAssistantId, state) => (activeAssistantId ? state.documentAccessByAssistant[activeAssistantId] ?? [] : [])
);

/** Estado do indice de busca do assistente ativo (RF-31, PC-D2). */
export const selectActiveIndexStatus = createSelector(
  selectActiveAssistantId,
  selectDocumentsState,
  (activeAssistantId, state) => (activeAssistantId ? state.indexStatusByAssistant[activeAssistantId] ?? null : null)
);
