/**
 * Fatia ``assistants`` (SPEC-022): os mesmos cenarios que estavam em
 * nexus.reducer.spec.ts para criacao, exclusao, edicao (CT-136), grupos
 * (SPEC-004) e grupos do Keycloak (PC-D6).
 */
import "@angular/compiler";
import { describe, expect, it } from "vitest";

import { Assistant } from "../../shared/models/nexus.models";
import { initialUiState, uiReducer } from "../ui/ui.reducer";
import { assistantsActions } from "./assistants.actions";
import { AssistantsState, assistantsReducer, initialAssistantsState } from "./assistants.reducer";
import { selectAvailableGroups } from "./assistants.selectors";

const assistant = (id: string): Assistant => ({
  id,
  name: `Assistant ${id}`,
  description: null,
  initial_prompt: null,
  created_at: "2026-04-30T10:00:00Z"
});

describe("assistentes", () => {
  it("adds a newly created assistant at the top and stops loading", () => {
    const loading = assistantsReducer(
      { ...initialAssistantsState, assistants: [assistant("assistant-0")] },
      assistantsActions.createAssistant({
        name: "Novo",
        description: null,
        initialPrompt: null,
        documentFiles: [],
        documentMetadata: {}
      })
    );
    expect(loading.loading.createAssistant).toBe(true);
    const next = assistantsReducer(loading, assistantsActions.createAssistantSuccess({ assistant: assistant("assistant-1") }));
    expect(next.assistants.map((item) => item.id)).toEqual(["assistant-1", "assistant-0"]);
    expect(next.loading.createAssistant).toBe(false);
  });

  it("removes a deleted assistant from the list and stops loading", () => {
    const state: AssistantsState = {
      ...initialAssistantsState,
      assistants: [assistant("assistant-1"), assistant("assistant-2")],
      loading: { ...initialAssistantsState.loading, deleteAssistant: true }
    };
    const next = assistantsReducer(
      state,
      assistantsActions.deleteAssistantSuccess({ assistantId: "assistant-1", fallbackAssistantId: "assistant-2" })
    );
    expect(next.assistants.map((item) => item.id)).toEqual(["assistant-2"]);
    expect(next.loading.deleteAssistant).toBe(false);
  });

  it("stores the groups returned for an assistant (SPEC-004)", () => {
    const state = assistantsReducer(
      {
        ...initialAssistantsState,
        assistants: [assistant("assistant-1"), assistant("assistant-2")],
        loading: { ...initialAssistantsState.loading, assistantGroups: true }
      },
      assistantsActions.setAssistantGroupsSuccess({ assistantId: "assistant-1", groups: ["financeiro", "rh"] })
    );
    expect(state.assistants[0]?.groups).toEqual(["financeiro", "rh"]);
    expect(state.assistants[1]?.groups).toBeUndefined();
    expect(state.loading.assistantGroups).toBe(false);
  });

  it("keeps the Keycloak groups and falls back to free text when unavailable (PC-D6)", () => {
    expect(selectAvailableGroups.projector(initialAssistantsState)).toBeNull();
    const loaded = assistantsReducer(
      initialAssistantsState,
      assistantsActions.loadAvailableGroupsSuccess({ groups: ["financeiro", "rh"] })
    );
    expect(selectAvailableGroups.projector(loaded)).toEqual(["financeiro", "rh"]);
    const failed = assistantsReducer(loaded, assistantsActions.loadAvailableGroupsFailure());
    expect(failed.availableGroups).toBeNull();
    expect(uiReducer(initialUiState, assistantsActions.loadAvailableGroupsFailure()).error).toBeNull();
  });
});

describe("updateAssistant (CT-136, SPEC-017)", () => {
  it("troca o item na lista e mantem a ordem", () => {
    const state: AssistantsState = {
      ...initialAssistantsState,
      assistants: [assistant("assistant-1"), assistant("assistant-2")]
    };
    const loading = assistantsReducer(
      state,
      assistantsActions.updateAssistant({
        assistantId: "assistant-2",
        input: { name: "Novo nome", description: null, initial_prompt: "p" }
      })
    );
    expect(loading.loading.updateAssistant).toBe(true);

    const updated = { ...assistant("assistant-2"), name: "Novo nome", initial_prompt: "p" };
    const next = assistantsReducer(loading, assistantsActions.updateAssistantSuccess({ assistant: updated }));

    expect(next.assistants.map((item) => item.name)).toEqual(["Assistant assistant-1", "Novo nome"]);
    expect(next.loading.updateAssistant).toBe(false);
  });

  it("guarda o erro e libera o botao na falha", () => {
    const next = assistantsReducer(
      { ...initialAssistantsState, loading: { ...initialAssistantsState.loading, updateAssistant: true } },
      assistantsActions.updateAssistantFailure({ error: "O prompt pode ter até 4000 caracteres." })
    );
    expect(next.loading.updateAssistant).toBe(false);
    expect(
      uiReducer(initialUiState, assistantsActions.updateAssistantFailure({ error: "O prompt pode ter até 4000 caracteres." }))
        .error
    ).toContain("4000");
  });
});
