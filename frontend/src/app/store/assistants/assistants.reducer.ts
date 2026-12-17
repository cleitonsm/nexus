import { createReducer, on } from "@ngrx/store";

import {
  Assistant
} from "../../shared/models/nexus.models";
import { assistantsActions } from "./assistants.actions";

export const assistantsFeatureKey = "assistants";

export interface AssistantsState {
  assistants: Assistant[];
  /** Grupos do Keycloak (PC-D6); ``null`` quando a lista nao esta disponivel. */
  availableGroups: string[] | null;
  createAssistantModalOpen: boolean;
  loading: {
    assistants: boolean;
    createAssistant: boolean;
    updateAssistant: boolean;
    deleteAssistant: boolean;
    assistantGroups: boolean;
  };
}

export const initialAssistantsState: AssistantsState = {
  assistants: [],
  availableGroups: null,
  createAssistantModalOpen: false,
  loading: {
    assistants: false,
    createAssistant: false,
    updateAssistant: false,
    deleteAssistant: false,
    assistantGroups: false
  }
};

export const assistantsReducer = createReducer(
  initialAssistantsState,
  on(assistantsActions.openCreateAssistantModal, (state) => ({
    ...state,
    createAssistantModalOpen: true
  })),
  on(assistantsActions.closeCreateAssistantModal, (state) => ({
    ...state,
    createAssistantModalOpen: false
  })),

  on(assistantsActions.loadAssistants, (state) => ({
    ...state,
    loading: { ...state.loading, assistants: true }
  })),
  on(assistantsActions.loadAssistantsSuccess, (state, { assistants }) => ({
    ...state,
    assistants,
    loading: { ...state.loading, assistants: false }
  })),
  on(assistantsActions.loadAssistantsFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, assistants: false }
  })),

  on(assistantsActions.createAssistant, (state) => ({
    ...state,
    loading: { ...state.loading, createAssistant: true }
  })),
  on(assistantsActions.createAssistantSuccess, (state, { assistant }) => ({
    ...state,
    assistants: [assistant, ...state.assistants],
    loading: { ...state.loading, createAssistant: false }
  })),
  on(assistantsActions.createAssistantFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, createAssistant: false }
  })),
  on(assistantsActions.updateAssistant, (state) => ({
    ...state,
    loading: { ...state.loading, updateAssistant: true }
  })),
  // SPEC-017 (RF-110): trocar o item atualiza barra lateral, cartoes e modal.
  on(assistantsActions.updateAssistantSuccess, (state, { assistant }) => ({
    ...state,
    assistants: state.assistants.map((item) => (item.id === assistant.id ? assistant : item)),
    loading: { ...state.loading, updateAssistant: false }
  })),
  on(assistantsActions.updateAssistantFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, updateAssistant: false }
  })),
  on(assistantsActions.deleteAssistant, (state) => ({
    ...state,
    loading: { ...state.loading, deleteAssistant: true }
  })),
  on(assistantsActions.deleteAssistantSuccess, (state, { assistantId }) => ({
    ...state,
    assistants: state.assistants.filter((assistant) => assistant.id !== assistantId),
    loading: { ...state.loading, deleteAssistant: false }
  })),
  on(assistantsActions.deleteAssistantFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, deleteAssistant: false }
  })),

  // SPEC-010 (D5): selecionar um assistente abre o chat em branco; as recentes
  // ficam na barra lateral e a primeira pergunta cria a conversa.
  on(assistantsActions.setAssistantGroups, (state) => ({
    ...state,
    loading: { ...state.loading, assistantGroups: true }
  })),
  on(assistantsActions.setAssistantGroupsSuccess, (state, { assistantId, groups }) => ({
    ...state,
    assistants: state.assistants.map((assistant) =>
      assistant.id === assistantId ? { ...assistant, groups } : assistant
    ),
    loading: { ...state.loading, assistantGroups: false }
  })),
  on(assistantsActions.setAssistantGroupsFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, assistantGroups: false }
  })),

  on(assistantsActions.loadAvailableGroupsSuccess, (state, { groups }) => ({
    ...state,
    availableGroups: groups
  })),
  on(assistantsActions.loadAvailableGroupsFailure, (state) => ({
    ...state,
    availableGroups: null
  }))
);
