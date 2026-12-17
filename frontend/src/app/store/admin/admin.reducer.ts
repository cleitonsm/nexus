import { createReducer, on } from "@ngrx/store";

import {
  AuditEvent,
  Conversation,
  ConversationDetail,
  MessageFeedback,
  UsageLimits,
  UsageReport
} from "../../shared/models/nexus.models";
import { adminActions } from "./admin.actions";

export const adminFeatureKey = "admin";

export interface AdminState {
  /** Conversas anteriores a autenticacao e a aberta para leitura (PC-D5). */
  archivedConversations: Conversation[];
  archivedConversationDetail: ConversationDetail | null;
  auditEvents: AuditEvent[];
  /** Avaliacoes negativas para o curador (RN-33). */
  curatorFeedback: MessageFeedback[];
  usageReport: UsageReport | null;
  usageLimits: UsageLimits | null;
  loading: {
    auditEvents: boolean;
    curatorFeedback: boolean;
    reviewFeedback: boolean;
    exportFeedback: boolean;
    usageReport: boolean;
    usageLimits: boolean;
    saveUsageLimits: boolean;
    archivedConversations: boolean;
    archivedAction: boolean;
  };
}

export const initialAdminState: AdminState = {
  archivedConversations: [],
  archivedConversationDetail: null,
  auditEvents: [],
  curatorFeedback: [],
  usageReport: null,
  usageLimits: null,
  loading: {
    auditEvents: false,
    curatorFeedback: false,
    reviewFeedback: false,
    exportFeedback: false,
    usageReport: false,
    usageLimits: false,
    saveUsageLimits: false,
    archivedConversations: false,
    archivedAction: false
  }
};

export const adminReducer = createReducer(
  initialAdminState,
  on(adminActions.loadCuratorFeedback, (state) => ({
    ...state,
    loading: { ...state.loading, curatorFeedback: true }
  })),
  on(adminActions.loadCuratorFeedbackSuccess, (state, { items }) => ({
    ...state,
    curatorFeedback: items,
    loading: { ...state.loading, curatorFeedback: false }
  })),
  on(adminActions.loadCuratorFeedbackFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, curatorFeedback: false }
  })),
  on(adminActions.reviewFeedback, (state) => ({
    ...state,
    loading: { ...state.loading, reviewFeedback: true }
  })),
  on(adminActions.reviewFeedbackSuccess, (state, { feedback }) => ({
    ...state,
    // Revisada, sai da fila de pendentes.
    curatorFeedback: state.curatorFeedback.filter((item) => item.id !== feedback.id),
    loading: { ...state.loading, reviewFeedback: false }
  })),
  on(adminActions.reviewFeedbackFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, reviewFeedback: false }
  })),
  on(adminActions.exportFeedback, (state) => ({
    ...state,
    loading: { ...state.loading, exportFeedback: true }
  })),
  on(adminActions.exportFeedbackSuccess, (state) => ({
    ...state,
    loading: { ...state.loading, exportFeedback: false }
  })),
  on(adminActions.exportFeedbackFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, exportFeedback: false }
  })),

  on(adminActions.loadUsageReport, (state) => ({
    ...state,
    loading: { ...state.loading, usageReport: true }
  })),
  on(adminActions.loadUsageReportSuccess, (state, { report }) => ({
    ...state,
    usageReport: report,
    loading: { ...state.loading, usageReport: false }
  })),
  on(adminActions.loadUsageReportFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, usageReport: false }
  })),
  on(adminActions.loadUsageLimits, (state) => ({
    ...state,
    loading: { ...state.loading, usageLimits: true }
  })),
  on(adminActions.loadUsageLimitsSuccess, (state, { limits }) => ({
    ...state,
    usageLimits: limits,
    loading: { ...state.loading, usageLimits: false }
  })),
  on(adminActions.loadUsageLimitsFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, usageLimits: false }
  })),
  on(adminActions.saveUsageLimits, (state) => ({
    ...state,
    loading: { ...state.loading, saveUsageLimits: true }
  })),
  on(adminActions.saveUsageLimitsSuccess, (state, { limits }) => ({
    ...state,
    usageLimits: limits,
    loading: { ...state.loading, saveUsageLimits: false }
  })),
  on(adminActions.saveUsageLimitsFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, saveUsageLimits: false }
  })),


  on(adminActions.loadArchivedConversations, (state) => ({
    ...state,
    loading: { ...state.loading, archivedConversations: true }
  })),
  on(adminActions.loadArchivedConversationsSuccess, (state, { conversations }) => ({
    ...state,
    archivedConversations: conversations,
    loading: { ...state.loading, archivedConversations: false }
  })),
  on(adminActions.loadArchivedConversationsFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, archivedConversations: false }
  })),
  on(adminActions.openArchivedConversation, adminActions.deleteArchivedConversation, (state) => ({
    ...state,
    loading: { ...state.loading, archivedAction: true }
  })),
  on(adminActions.openArchivedConversationSuccess, (state, { conversation }) => ({
    ...state,
    archivedConversationDetail: conversation,
    loading: { ...state.loading, archivedAction: false }
  })),
  on(adminActions.closeArchivedConversation, (state) => ({
    ...state,
    archivedConversationDetail: null
  })),
  on(adminActions.deleteArchivedConversationSuccess, (state, { conversationId }) => ({
    ...state,
    archivedConversations: state.archivedConversations.filter(
      (item) => item.id !== conversationId
    ),
    archivedConversationDetail:
      state.archivedConversationDetail?.id === conversationId
        ? null
        : state.archivedConversationDetail,
    loading: { ...state.loading, archivedAction: false }
  })),
  on(
    adminActions.openArchivedConversationFailure,
    adminActions.deleteArchivedConversationFailure,
    (state, { error }) => ({
      ...state,
      loading: { ...state.loading, archivedAction: false },
    })
  ),

  on(adminActions.loadAuditEvents, (state) => ({
    ...state,
    loading: { ...state.loading, auditEvents: true }
  })),
  on(adminActions.loadAuditEventsSuccess, (state, { events }) => ({
    ...state,
    auditEvents: events,
    loading: { ...state.loading, auditEvents: false }
  })),
  on(adminActions.loadAuditEventsFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, auditEvents: false }
  }))
);
