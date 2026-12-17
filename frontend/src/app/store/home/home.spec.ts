/**
 * CT-128 (SPEC-016) na fatia ``home`` (SPEC-022): os mesmos cenarios que
 * estavam em nexus.reducer.spec.ts e nexus.effects.spec.ts.
 */
import "@angular/compiler";
import { Actions } from "@ngrx/effects";
import { Store } from "@ngrx/store";
import { Observable, Subject, of, throwError } from "rxjs";
import { describe, expect, it, vi } from "vitest";

import { HomeApiService } from "../../core/services/home-api.service";
import { Assistant } from "../../shared/models/nexus.models";
import { conversationsActions } from "../conversations/conversations.actions";
import { initialAssistantsState } from "../assistants/assistants.reducer";
import { initialUiState, uiReducer } from "../ui/ui.reducer";
import { homeActions } from "./home.actions";
import {
  applyDefaultAssistantEffect,
  loadHomeAssistantsTriggerEffect,
  saveHomeAssistantsEffect
} from "./home.effects";
import { homeReducer, initialHomeState } from "./home.reducer";
import { selectHomeAssistantsDialog, selectHomeCards } from "./home.selectors";
import { assistantsActions } from "../assistants/assistants.actions";

function collect<T>(source: Observable<T>): T[] {
  const received: T[] = [];
  source.subscribe((value) => received.push(value));
  return received;
}

function actionsOf(stream: Subject<unknown>): Actions {
  return new Actions(stream as Observable<never>);
}

function api(overrides: Record<string, unknown>): HomeApiService {
  return overrides as unknown as HomeApiService;
}

const assistant = (id: string): Assistant => ({
  id,
  name: `Assistant ${id}`,
  description: null,
  initial_prompt: null,
  created_at: "2026-04-30T10:00:00Z"
});

describe("home assistants (CT-128, SPEC-016)", () => {
  const home = { assistant_ids: ["b", "a"], default_assistant_id: "b", max: 4, customized: true };

  it("closes the dialog on save and keeps it open with the error on failure", () => {
    let state = homeReducer(initialHomeState, homeActions.openHomeAssistantsDialog());
    state = homeReducer(state, homeActions.saveHomeAssistants({ assistantIds: ["b"], defaultAssistantId: "b" }));
    expect(state.saving).toBe(true);
    // Durante o envio o modal nao fecha.
    expect(homeReducer(state, homeActions.closeHomeAssistantsDialog()).dialogOpen).toBe(true);

    const failed = homeReducer(state, homeActions.saveHomeAssistantsFailure({ error: "limite" }));
    expect(failed.dialogOpen).toBe(true);
    expect(failed.error).toBe("limite");
    expect(uiReducer(initialUiState, homeActions.saveHomeAssistantsFailure({ error: "limite" })).error).toBeNull();

    const saved = homeReducer(state, homeActions.saveHomeAssistantsSuccess({ homeAssistants: home }));
    expect(saved.dialogOpen).toBe(false);
    expect(saved.homeAssistants).toEqual(home);
  });

  it("closes the dialog and clears its error when not saving", () => {
    const failed = homeReducer(
      { ...initialHomeState, dialogOpen: true },
      homeActions.saveHomeAssistantsFailure({ error: "limite" })
    );
    expect(homeReducer(failed, homeActions.closeHomeAssistantsDialog())).toEqual({
      ...failed,
      dialogOpen: false,
      error: null
    });
    expect(homeReducer(failed, homeActions.openHomeAssistantsDialog()).error).toBeNull();
  });

  it("selects the home cards with the default first", () => {
    const state = homeReducer(initialHomeState, homeActions.loadHomeAssistantsSuccess({ homeAssistants: home }));
    const cards = selectHomeCards.projector(["a", "b", "c"].map(assistant), state);
    expect(cards.assistants.map((item) => item.id)).toEqual(["b", "a"]);
    expect(cards.defaultId).toBe("b");
  });

  it("reads the cards from the nexus and home slices", () => {
    const cards = selectHomeCards({
      assistants: { ...initialAssistantsState, assistants: ["a", "b"].map(assistant) },
      home: { ...initialHomeState, homeAssistants: home }
    });
    expect(cards.defaultId).toBe("b");
    expect(selectHomeAssistantsDialog({ home: { ...initialHomeState, saving: true } })).toEqual({
      open: false,
      saving: true,
      error: null
    });
  });
});

describe("home assistants effects (CT-128, SPEC-016)", () => {
  const home = {
    assistant_ids: ["a2", "a1"],
    default_assistant_id: "a2",
    max: 4,
    customized: true
  };
  const assistants = ["a1", "a2"].map((id) => ({
    id,
    name: id,
    description: null,
    initial_prompt: null,
    created_at: "2026-10-28T00:00:00Z"
  }));

  function storeWith(conversations: Record<string, unknown>): Store {
    const state = {
      conversations: { ...conversations },
      assistants: { ...initialAssistantsState, assistants },
      home: { ...initialHomeState, homeAssistants: home }
    };
    return {
      select: (selector: (value: unknown) => unknown) => of(selector(state))
    } as unknown as Store;
  }

  it("reloads the quick access whenever the assistant list changes", () => {
    const actions = new Subject<unknown>();
    const received = collect(loadHomeAssistantsTriggerEffect(actionsOf(actions)));
    actions.next(assistantsActions.loadAssistantsSuccess({ assistants }));
    actions.next(assistantsActions.deleteAssistantSuccess({ assistantId: "a1", fallbackAssistantId: "a2" }));
    actions.next(conversationsActions.selectAssistant({ assistantId: "a1" }));
    expect(received.map((action) => action.type)).toEqual([
      homeActions.loadHomeAssistants.type,
      homeActions.loadHomeAssistants.type
    ]);
  });

  it("sends the choice and reports the API code on failure", () => {
    const actions = new Subject<unknown>();
    const save = vi
      .fn()
      .mockReturnValueOnce(of(home))
      .mockReturnValueOnce(
        throwError(() => ({ status: 422, error: { detail: { code: "home_assistants_limit" } } }))
      );
    const received = collect(saveHomeAssistantsEffect(actionsOf(actions), api({ saveHomeAssistants: save })));
    const choice = homeActions.saveHomeAssistants({ assistantIds: ["a2", "a1"], defaultAssistantId: "a2" });
    actions.next(choice);
    actions.next(choice);
    expect(save).toHaveBeenCalledWith({ assistant_ids: ["a2", "a1"], default_assistant_id: "a2" });
    expect(received[0]).toEqual(homeActions.saveHomeAssistantsSuccess({ homeAssistants: home }));
    expect(received[1].type).toBe(homeActions.saveHomeAssistantsFailure.type);
  });

  it("applies the default on load when nothing is active (D5)", () => {
    const actions = new Subject<unknown>();
    const received = collect(
      applyDefaultAssistantEffect(
        actionsOf(actions),
        storeWith({ activeAssistantId: null, currentConversationId: null })
      )
    );
    actions.next(homeActions.loadHomeAssistantsSuccess({ homeAssistants: home }));
    expect(received).toEqual([conversationsActions.applyDefaultAssistant({ assistantId: "a2" })]);
  });

  it("keeps the user's choice on reload and never touches an open conversation", () => {
    const actions = new Subject<unknown>();
    const active = collect(
      applyDefaultAssistantEffect(
        actionsOf(actions),
        storeWith({ activeAssistantId: "a1", currentConversationId: null })
      )
    );
    const open = collect(
      applyDefaultAssistantEffect(
        actionsOf(actions),
        storeWith({ activeAssistantId: null, currentConversationId: "c1" })
      )
    );
    actions.next(homeActions.loadHomeAssistantsSuccess({ homeAssistants: home }));
    actions.next(homeActions.saveHomeAssistantsSuccess({ homeAssistants: home }));
    expect(active).toEqual([conversationsActions.applyDefaultAssistant({ assistantId: "a2" })]);
    expect(open).toEqual([]);
  });
});
