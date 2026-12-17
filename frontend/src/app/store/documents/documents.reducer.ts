import { createReducer, on } from "@ngrx/store";

import {
  DocumentAccess,
  IndexStatus
} from "../../shared/models/nexus.models";
import { conversationsActions } from "../conversations/conversations.actions";
import { documentsActions } from "./documents.actions";
import { assistantsActions } from "../assistants/assistants.actions";

export const documentsFeatureKey = "documents";

export interface DocumentsState {
  documents: DocumentAccess[];
  /** Documentos de cada assistente com a restricao por grupo (RF-43). */
  documentAccessByAssistant: Record<string, DocumentAccess[]>;
  /** Estado do indice de busca por assistente (RF-31, PC-D2). */
  indexStatusByAssistant: Record<string, IndexStatus>;
  loading: {
    uploadDocument: boolean;
    documentAccess: boolean;
    documentAction: boolean;
    documentGroups: boolean;
    indexStatus: boolean;
    startReindex: boolean;
  };
}

export const initialDocumentsState: DocumentsState = {
  documents: [],
  documentAccessByAssistant: {},
  indexStatusByAssistant: {},
  loading: {
    uploadDocument: false,
    documentAccess: false,
    documentAction: false,
    documentGroups: false,
    indexStatus: false,
    startReindex: false
  }
};

export const documentsReducer = createReducer(
  initialDocumentsState,
  on(documentsActions.uploadDocument, (state) => ({
    ...state,
    loading: { ...state.loading, uploadDocument: true }
  })),
  on(documentsActions.uploadDocumentSuccess, (state, { document }) => ({
    ...state,
    documents: [document, ...state.documents],
    loading: { ...state.loading, uploadDocument: false }
  })),
  on(documentsActions.uploadDocumentFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, uploadDocument: false }
  })),

  on(documentsActions.loadDocumentAccess, (state, { background }) =>
    // A consulta periodica nao pisca o aviso nem apaga um erro sendo exibido.
    background
      ? state
      : { ...state, loading: { ...state.loading, documentAccess: true } }
  ),
  on(documentsActions.loadDocumentAccessSuccess, (state, { assistantId, documents }) => ({
    ...state,
    documentAccessByAssistant: {
      ...state.documentAccessByAssistant,
      [assistantId]: documents
    },
    loading: { ...state.loading, documentAccess: false }
  })),
  on(documentsActions.loadDocumentAccessFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, documentAccess: false }
  })),

  on(documentsActions.setDocumentGroups, (state) => ({
    ...state,
    loading: { ...state.loading, documentGroups: true }
  })),
  on(documentsActions.setDocumentGroupsSuccess, (state, { document }) => ({
    ...state,
    documentAccessByAssistant: {
      ...state.documentAccessByAssistant,
      [document.assistant_id]: (
        state.documentAccessByAssistant[document.assistant_id] ?? []
      ).map((item) => (item.id === document.id ? document : item))
    },
    loading: { ...state.loading, documentGroups: false }
  })),
  on(documentsActions.setDocumentGroupsFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, documentGroups: false }
  })),

  on(
    documentsActions.deleteDocument,
    documentsActions.replaceDocument,
    documentsActions.reprocessDocument,
    (state) => ({
      ...state,
      loading: { ...state.loading, documentAction: true },
    })
  ),
  on(documentsActions.deleteDocumentSuccess, (state, { assistantId, documentId }) => ({
    ...state,
    documentAccessByAssistant: {
      ...state.documentAccessByAssistant,
      // A nova versao pendente sai junto com a vigente (RF-50).
      [assistantId]: (state.documentAccessByAssistant[assistantId] ?? []).filter(
        (item) => item.id !== documentId && item.replaces_document_id !== documentId
      )
    },
    loading: { ...state.loading, documentAction: false }
  })),
  on(
    documentsActions.replaceDocumentSuccess,
    documentsActions.reprocessDocumentSuccess,
    (state, { document }) => ({
      ...state,
      documentAccessByAssistant: {
        ...state.documentAccessByAssistant,
        [document.assistant_id]: upsertDocument(
          state.documentAccessByAssistant[document.assistant_id] ?? [],
          document
        )
      },
      loading: { ...state.loading, documentAction: false }
    })
  ),
  on(
    documentsActions.deleteDocumentFailure,
    documentsActions.replaceDocumentFailure,
    documentsActions.reprocessDocumentFailure,
    (state, { error }) => ({
      ...state,
      loading: { ...state.loading, documentAction: false },
    })
  ),

  on(documentsActions.loadIndexStatus, (state, { background }) =>
    background
      ? state
      : { ...state, loading: { ...state.loading, indexStatus: true } }
  ),
  on(documentsActions.loadIndexStatusSuccess, (state, { status }) => ({
    ...state,
    indexStatusByAssistant: {
      ...state.indexStatusByAssistant,
      [status.assistant_id]: status
    },
    loading: { ...state.loading, indexStatus: false }
  })),
  on(documentsActions.loadIndexStatusFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, indexStatus: false }
  })),
  on(documentsActions.startReindex, (state) => ({
    ...state,
    loading: { ...state.loading, startReindex: true }
  })),
  on(documentsActions.startReindexSuccess, (state, { job }) => {
    const current = state.indexStatusByAssistant[job.assistant_id];
    return {
      ...state,
      indexStatusByAssistant: current
        ? {
            ...state.indexStatusByAssistant,
            [job.assistant_id]: { ...current, last_reindex: job }
          }
        : state.indexStatusByAssistant,
      loading: { ...state.loading, startReindex: false }
    };
  }),
  on(documentsActions.startReindexFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, startReindex: false }
  })),

  // Os documentos do assistente excluido saem da lista (como antes da SPEC-022).
  on(assistantsActions.deleteAssistantSuccess, (state, { assistantId }) => ({
    ...state,
    documents: state.documents.filter((document) => document.assistant_id !== assistantId)
  }))
);

function upsertDocument(
  documents: readonly DocumentAccess[],
  document: DocumentAccess
): DocumentAccess[] {
  return documents.some((item) => item.id === document.id)
    ? documents.map((item) => (item.id === document.id ? document : item))
    : [document, ...documents];
}
