/**
 * Fatia ``documents`` (SPEC-022): os mesmos cenarios que estavam em
 * nexus.reducer.spec.ts para acesso por grupo, ciclo de vida e indice.
 */
import "@angular/compiler";
import { describe, expect, it } from "vitest";

import { DocumentAccess, IndexStatus } from "../../shared/models/nexus.models";
import { conversationsActions } from "../conversations/conversations.actions";
import { initialConversationsState } from "../conversations/conversations.reducer";
import { initialUiState, uiReducer } from "../ui/ui.reducer";
import { documentsActions } from "./documents.actions";
import { DocumentsState, documentsReducer, initialDocumentsState } from "./documents.reducer";
import { selectActiveDocumentAccess, selectActiveIndexStatus } from "./documents.selectors";
import { assistantsActions } from "../assistants/assistants.actions";

function withActive(activeAssistantId: string | null, documents: DocumentsState) {
  return { conversations: { ...initialConversationsState, activeAssistantId }, documents };
}

describe("document access (SPEC-004)", () => {
  const documentAccess = (id: string, groups: string[] = []): DocumentAccess => ({
    id,
    assistant_id: "assistant-1",
    source_name: `${id}.md`,
    created_at: "2026-10-07T10:00:00Z",
    chunk_count: 3,
    groups,
    status: "indexado",
    version: 1,
    failure_reason: null,
    size_bytes: 100,
    replaces_document_id: null,
    content_hash: `hash-${id}`,
    has_original: true
  });

  it("keeps the documents of each assistant and exposes the active one", () => {
    const loaded = documentsReducer(
      initialDocumentsState,
      documentsActions.loadDocumentAccessSuccess({
        assistantId: "assistant-1",
        documents: [documentAccess("doc-1"), documentAccess("doc-2", ["diretoria"])]
      })
    );

    expect(selectActiveDocumentAccess(withActive("assistant-1", loaded)).map((item) => item.id)).toEqual([
      "doc-1",
      "doc-2"
    ]);
    expect(
      selectActiveDocumentAccess(withActive("assistant-2", loaded))
    ).toEqual([]);
    expect(selectActiveDocumentAccess(withActive(null, loaded))).toEqual(
      []
    );
  });

  it("replaces only the document whose restriction changed", () => {
    const loaded = documentsReducer(
      initialDocumentsState,
      documentsActions.loadDocumentAccessSuccess({
        assistantId: "assistant-1",
        documents: [documentAccess("doc-1"), documentAccess("doc-2")]
      })
    );
    const restricted = documentsReducer(
      { ...loaded, loading: { ...loaded.loading, documentGroups: true } },
      documentsActions.setDocumentGroupsSuccess({ document: documentAccess("doc-2", ["diretoria"]) })
    );

    expect(restricted.documentAccessByAssistant["assistant-1"]).toEqual([
      documentAccess("doc-1"),
      documentAccess("doc-2", ["diretoria"])
    ]);
    expect(restricted.loading.documentGroups).toBe(false);
  });

  it("surfaces a refused change as an error and stops loading", () => {
    const state = documentsReducer(
      { ...initialDocumentsState, loading: { ...initialDocumentsState.loading, documentGroups: true } },
      documentsActions.setDocumentGroupsFailure({ error: "Você não tem permissão para esta operação." })
    );

    expect(
      uiReducer(initialUiState, documentsActions.setDocumentGroupsFailure({ error: "Você não tem permissão para esta operação." }))
        .error
    ).toBe("Você não tem permissão para esta operação.");
    expect(state.loading.documentGroups).toBe(false);
  });
});

describe("document lifecycle (SPEC-005)", () => {
  const document = (id: string, changes: Partial<DocumentAccess> = {}): DocumentAccess => ({
    id,
    assistant_id: "assistant-1",
    source_name: `${id}.md`,
    created_at: "2026-10-08T10:00:00Z",
    chunk_count: 0,
    groups: [],
    status: "pendente",
    version: 1,
    failure_reason: null,
    size_bytes: 100,
    replaces_document_id: null,
    content_hash: `hash-${id}`,
    has_original: true,
    ...changes
  });

  const loaded = (documents: DocumentAccess[]): DocumentsState =>
    documentsReducer(
      initialDocumentsState,
      documentsActions.loadDocumentAccessSuccess({ assistantId: "assistant-1", documents })
    );

  it("background polling neither shows the loading notice nor clears an error", () => {
    const state = loaded([document("doc-1")]);
    const shown = { ...initialUiState, error: "Arquivo duplicado." };
    const polled = documentsReducer(
      state,
      documentsActions.loadDocumentAccess({ assistantId: "assistant-1", background: true })
    );
    expect(polled.loading.documentAccess).toBe(false);
    expect(
      uiReducer(shown, documentsActions.loadDocumentAccess({ assistantId: "assistant-1", background: true })).error
    ).toBe("Arquivo duplicado.");

    const explicit = documentsReducer(
      state,
      documentsActions.loadDocumentAccess({ assistantId: "assistant-1" })
    );
    expect(explicit.loading.documentAccess).toBe(true);
    expect(uiReducer(shown, documentsActions.loadDocumentAccess({ assistantId: "assistant-1" })).error).toBeNull();
  });

  it("removes a deleted document together with its pending version", () => {
    const state = loaded([
      document("doc-1", { status: "indexado" }),
      document("doc-1-v2", { version: 2, replaces_document_id: "doc-1" }),
      document("doc-2", { status: "indexado" })
    ]);
    const deleted = documentsReducer(
      { ...state, loading: { ...state.loading, documentAction: true } },
      documentsActions.deleteDocumentSuccess({ assistantId: "assistant-1", documentId: "doc-1" })
    );
    expect(deleted.documentAccessByAssistant["assistant-1"]?.map((item) => item.id)).toEqual([
      "doc-2"
    ]);
    expect(deleted.loading.documentAction).toBe(false);
  });

  it("adds the new version and updates a reprocessed document", () => {
    const state = loaded([
      document("doc-1", { status: "indexado" }),
      document("doc-2", { status: "falhou", failure_reason: "Sem texto." })
    ]);
    const replaced = documentsReducer(
      state,
      documentsActions.replaceDocumentSuccess({
        document: document("doc-1-v2", { version: 2, replaces_document_id: "doc-1" })
      })
    );
    expect(replaced.documentAccessByAssistant["assistant-1"]?.map((item) => item.id)).toEqual([
      "doc-1-v2",
      "doc-1",
      "doc-2"
    ]);
    const reprocessed = documentsReducer(
      replaced,
      documentsActions.reprocessDocumentSuccess({ document: document("doc-2") })
    );
    expect(
      reprocessed.documentAccessByAssistant["assistant-1"]?.find((item) => item.id === "doc-2")
    ).toEqual(document("doc-2"));
  });

  it("shows a refused action as an error", () => {
    const state = documentsReducer(
      { ...initialDocumentsState, loading: { ...initialDocumentsState.loading, documentAction: true } },
      documentsActions.deleteDocumentFailure({ error: "a reindex is in progress for this assistant." })
    );
    expect(state.loading.documentAction).toBe(false);
    expect(
      uiReducer(initialUiState, documentsActions.deleteDocumentFailure({ error: "a reindex is in progress for this assistant." }))
        .error
    ).toBe("a reindex is in progress for this assistant.");
  });
});

describe("index status (RF-31, PC-D2)", () => {
  const indexStatus = (changes: Partial<IndexStatus> = {}): IndexStatus => ({
    assistant_id: "assistant-1",
    embedding_model: "modelo",
    pipeline_version: "3",
    collection_name: "assistant-assistant-1-v1",
    outdated: false,
    documents_total: 2,
    documents_indexed: 2,
    documents_without_original: [],
    last_reindex: null,
    sparse_parameters_changed: true,
    sparse_parameters_recorded: { k1: 1.2, b: 0.75, average_length: 64 },
    sparse_parameters_current: { k1: 1.5, b: 0.75, average_length: 64 },
    ...changes
  });

  it("stores the status per assistant and exposes the active one", () => {
    const loading = documentsReducer(
      initialDocumentsState,
      documentsActions.loadIndexStatus({ assistantId: "assistant-1" })
    );
    expect(loading.loading.indexStatus).toBe(true);
    const loaded = documentsReducer(
      loading,
      documentsActions.loadIndexStatusSuccess({ status: indexStatus() })
    );
    expect(loaded.loading.indexStatus).toBe(false);
    expect(selectActiveIndexStatus.projector("assistant-1", loaded)?.sparse_parameters_changed).toBe(true);
    expect(selectActiveIndexStatus.projector("outro", loaded)).toBeNull();
  });

  it("background refresh does not show the loading indicator", () => {
    const state = documentsReducer(
      initialDocumentsState,
      documentsActions.loadIndexStatus({ assistantId: "assistant-1", background: true })
    );
    expect(state.loading.indexStatus).toBe(false);
  });

  it("records the started reindex in the status", () => {
    const base = documentsReducer(
      initialDocumentsState,
      documentsActions.loadIndexStatusSuccess({ status: indexStatus() })
    );
    const starting = documentsReducer(base, documentsActions.startReindex({ assistantId: "assistant-1" }));
    expect(starting.loading.startReindex).toBe(true);
    const started = documentsReducer(
      starting,
      documentsActions.startReindexSuccess({
        job: {
          id: "job-1",
          assistant_id: "assistant-1",
          status: "running",
          target_collection: "assistant-assistant-1-v2",
          total_documents: 2,
          processed_documents: 0,
          error: null,
          started_at: "2026-10-08T10:00:00Z",
          finished_at: null
        }
      })
    );
    expect(started.loading.startReindex).toBe(false);
    expect(started.indexStatusByAssistant["assistant-1"].last_reindex?.status).toBe("running");
    const refused = documentsReducer(
      starting,
      documentsActions.startReindexFailure({ error: "a reindex is already running." })
    );
    expect(refused.loading.startReindex).toBe(false);
    expect(uiReducer(initialUiState, documentsActions.startReindexFailure({ error: "a reindex is already running." })).error).toBe(
      "a reindex is already running."
    );
  });
});

describe("assistente excluído (SPEC-022)", () => {
  it("tira da lista os documentos dele, como antes", () => {
    const state = documentsReducer(
      {
        ...initialDocumentsState,
        documents: [
          { id: "d1", assistant_id: "a1" } as DocumentAccess,
          { id: "d2", assistant_id: "a2" } as DocumentAccess
        ]
      },
      assistantsActions.deleteAssistantSuccess({ assistantId: "a1", fallbackAssistantId: "a2" })
    );
    expect(state.documents.map((item) => item.id)).toEqual(["d2"]);
  });
});
