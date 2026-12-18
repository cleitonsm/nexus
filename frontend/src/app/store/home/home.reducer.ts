import { createReducer, on } from "@ngrx/store";

import { HomeAssistants } from "../../shared/models/nexus.models";
import { homeActions } from "./home.actions";

export const homeFeatureKey = "home";

export interface HomeState {
  /** Acesso rapido efetivo; ``null`` antes da resposta da API. */
  homeAssistants: HomeAssistants | null;
  dialogOpen: boolean;
  /** Erro do modal de acesso rapido; nao vai para o aviso geral da tela. */
  error: string | null;
  saving: boolean;
}

export const initialHomeState: HomeState = {
  homeAssistants: null,
  dialogOpen: false,
  error: null,
  saving: false
};

export const homeReducer = createReducer(
  initialHomeState,
  on(homeActions.loadHomeAssistantsSuccess, (state, { homeAssistants }) => ({ ...state, homeAssistants })),
  on(homeActions.openHomeAssistantsDialog, (state) => ({ ...state, dialogOpen: true, error: null })),
  // Durante o envio o modal nao fecha.
  on(homeActions.closeHomeAssistantsDialog, (state) =>
    state.saving ? state : { ...state, dialogOpen: false, error: null }
  ),
  on(homeActions.saveHomeAssistants, (state) => ({ ...state, error: null, saving: true })),
  on(homeActions.saveHomeAssistantsSuccess, (state, { homeAssistants }) => ({
    ...state,
    homeAssistants,
    dialogOpen: false,
    saving: false
  })),
  on(homeActions.saveHomeAssistantsFailure, (state, { error }) => ({ ...state, error, saving: false }))
);
