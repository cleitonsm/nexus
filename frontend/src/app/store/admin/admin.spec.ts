/**
 * Fatia ``admin`` (SPEC-022): os mesmos cenarios que estavam em
 * nexus.reducer.spec.ts para auditoria, avaliacoes do curador, limites de uso e
 * conversas arquivadas.
 */
import "@angular/compiler";
import { describe, expect, it } from "vitest";

import { Conversation, MessageFeedback } from "../../shared/models/nexus.models";
import { nexusActions } from "../nexus.actions";
import { initialUiState, uiReducer } from "../ui/ui.reducer";
import { adminActions } from "./admin.actions";
import { AdminState, adminReducer, initialAdminState } from "./admin.reducer";
import { selectArchivedConversationDetail, selectArchivedConversations, selectAuditEvents } from "./admin.selectors";

describe("audit events (UC-13)", () => {
  it("replaces the audit events on each consultation", () => {
    const event = {
      id: "e1",
      occurred_at: "2026-10-07T12:00:00Z",
      user_id: "ana",
      action: "chat.question",
      resource_type: "assistant",
      resource_id: "assistant-1",
      details: { retrieved_documents: [{ source_name: "politica.md" }] }
    };
    const loading = adminReducer(
      initialAdminState,
      adminActions.loadAuditEvents({
        filters: { userId: "", action: "", assistantId: "", from: "", to: "" }
      })
    );
    const loaded = adminReducer(loading, adminActions.loadAuditEventsSuccess({ events: [event] }));

    expect(loading.loading.auditEvents).toBe(true);
    expect(selectAuditEvents({ admin: loaded })).toEqual([event]);
    expect(loaded.loading.auditEvents).toBe(false);
  });
});

describe("curator feedback and usage limits (SPEC-006)", () => {
  it("removes a reviewed item from the curator queue", () => {
    const pending: MessageFeedback = {
      id: "f-1",
      message_id: "m-2",
      conversation_id: "conv-1",
      assistant_id: "assistant-1",
      rating: "nao_util",
      comment: null,
      status: "pendente",
      created_at: "2026-10-08T12:00:00Z",
      updated_at: "2026-10-08T12:00:00Z"
    };
    let state = adminReducer(
      initialAdminState,
      adminActions.loadCuratorFeedbackSuccess({ items: [pending] })
    );
    state = adminReducer(
      state,
      adminActions.reviewFeedbackSuccess({ feedback: { ...pending, status: "validado" } })
    );
    expect(state.curatorFeedback).toEqual([]);
    expect(
      uiReducer(initialUiState, adminActions.reviewFeedbackSuccess({ feedback: { ...pending, status: "validado" } }))
        .notice
    ).toContain("validada");
  });

  it("keeps the saved usage limits and confirms the change", () => {
    const state = adminReducer(
      initialAdminState,
      adminActions.saveUsageLimitsSuccess({
        limits: { per_minute: 5, per_day: 100, source: "configurado" }
      })
    );
    expect(state.usageLimits?.per_minute).toBe(5);
    const ui = uiReducer(
      initialUiState,
      adminActions.saveUsageLimitsSuccess({ limits: { per_minute: 5, per_day: 100, source: "configurado" } })
    );
    expect(ui.notice).toContain("próxima pergunta");
    expect(uiReducer(ui, nexusActions.clearError()).notice).toBeNull();
  });
});

describe("archived conversations (PC-D5)", () => {
  const archived = (id: string): Conversation => ({
    id,
    assistant_id: "assistant-1",
    name: `Conversa ${id}`,
    created_at: "2026-01-10T10:00:00Z",
    updated_at: "2026-01-10T10:00:00Z",
    message_count: 2
  });

  it("loads the list and opens one conversation for reading", () => {
    const loading = adminReducer(initialAdminState, adminActions.loadArchivedConversations());
    expect(loading.loading.archivedConversations).toBe(true);
    const loaded = adminReducer(
      loading,
      adminActions.loadArchivedConversationsSuccess({
        conversations: [archived("c1"), archived("c2")]
      })
    );
    expect(selectArchivedConversations.projector(loaded).map((item) => item.id)).toEqual([
      "c1",
      "c2"
    ]);
    const opened = adminReducer(
      adminReducer(loaded, adminActions.openArchivedConversation({ conversationId: "c1" })),
      adminActions.openArchivedConversationSuccess({
        conversation: {
          id: "c1",
          assistant_id: "assistant-1",
          created_at: "2026-01-10T10:00:00Z",
          updated_at: "2026-01-10T10:00:00Z",
          messages: []
        }
      })
    );
    expect(opened.loading.archivedAction).toBe(false);
    expect(selectArchivedConversationDetail.projector(opened)?.id).toBe("c1");
    expect(adminReducer(opened, adminActions.closeArchivedConversation()).archivedConversationDetail).toBeNull();
  });

  it("removes a deleted conversation and closes it if it was open", () => {
    const state: AdminState = {
      ...initialAdminState,
      archivedConversations: [archived("c1"), archived("c2")],
      archivedConversationDetail: {
        id: "c1",
        assistant_id: "assistant-1",
        created_at: "2026-01-10T10:00:00Z",
        updated_at: "2026-01-10T10:00:00Z",
        messages: []
      }
    };
    const deleted = adminReducer(
      state,
      adminActions.deleteArchivedConversationSuccess({ conversationId: "c1" })
    );
    expect(deleted.archivedConversations.map((item) => item.id)).toEqual(["c2"]);
    expect(deleted.archivedConversationDetail).toBeNull();
    const refused = adminReducer(
      { ...state, loading: { ...state.loading, archivedAction: true } },
      adminActions.deleteArchivedConversationFailure({ error: "forbidden" })
    );
    expect(refused.loading.archivedAction).toBe(false);
    expect(uiReducer(initialUiState, adminActions.deleteArchivedConversationFailure({ error: "forbidden" })).error).toBe(
      "forbidden"
    );
  });
});
