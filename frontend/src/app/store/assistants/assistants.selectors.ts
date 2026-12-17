import { createFeatureSelector, createSelector } from "@ngrx/store";

import { AssistantsState, assistantsFeatureKey } from "./assistants.reducer";

export const selectAssistantsState = createFeatureSelector<AssistantsState>(assistantsFeatureKey);

/** Carregamento das acoes da fatia; ``selectLoadingState`` junta todas. */
export const selectAssistantsLoading = createSelector(selectAssistantsState, (state) => state.loading);

export const selectAssistants = createSelector(
  selectAssistantsState,
  (state) => state.assistants
);

export const selectCreateAssistantModalOpen = createSelector(
  selectAssistantsState,
  (state) => state.createAssistantModalOpen
);

export const selectAvailableGroups = createSelector(
  selectAssistantsState,
  (state) => state.availableGroups
);
