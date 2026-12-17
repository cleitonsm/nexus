import { createFeatureSelector, createSelector } from "@ngrx/store";

import { UiState, uiFeatureKey } from "./ui.reducer";

export const selectUiState = createFeatureSelector<UiState>(uiFeatureKey);
export const selectError = createSelector(selectUiState, (state) => state.error);
export const selectNotice = createSelector(selectUiState, (state) => state.notice);
