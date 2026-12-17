import { createFeatureSelector, createSelector } from "@ngrx/store";

import { resolveHomeCards } from "../../shared/home/home-assistants";
import type { AssistantsState } from "../assistants/assistants.reducer";
import { HomeState, homeFeatureKey } from "./home.reducer";

export const selectHomeState = createFeatureSelector<HomeState>(homeFeatureKey);

// Lido direto da fatia, sem importar nexus.selectors (que reexporta este arquivo).
const selectVisibleAssistants = createSelector(
  createFeatureSelector<AssistantsState>("assistants"),
  (state) => state.assistants
);

/** SPEC-016 (RF-104): cartoes da tela inicial, padrao primeiro. */
export const selectHomeCards = createSelector(selectVisibleAssistants, selectHomeState, (assistants, home) =>
  resolveHomeCards(assistants, home.homeAssistants)
);

export const selectHomeAssistantsDialog = createSelector(selectHomeState, (state) => ({
  open: state.dialogOpen,
  saving: state.saving,
  error: state.error
}));
