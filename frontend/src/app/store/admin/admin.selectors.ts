import { createFeatureSelector, createSelector } from "@ngrx/store";

import { AdminState, adminFeatureKey } from "./admin.reducer";

export const selectAdminState = createFeatureSelector<AdminState>(adminFeatureKey);

/** Carregamento das acoes da fatia; ``selectLoadingState`` junta todas. */
export const selectAdminLoading = createSelector(selectAdminState, (state) => state.loading);

export const selectArchivedConversations = createSelector(
  selectAdminState,
  (state) => state.archivedConversations
);

export const selectArchivedConversationDetail = createSelector(
  selectAdminState,
  (state) => state.archivedConversationDetail
);

export const selectAuditEvents = createSelector(selectAdminState, (state) => state.auditEvents);

export const selectCuratorFeedback = createSelector(
  selectAdminState,
  (state) => state.curatorFeedback
);

export const selectUsageReport = createSelector(selectAdminState, (state) => state.usageReport);

export const selectUsageLimits = createSelector(selectAdminState, (state) => state.usageLimits);
