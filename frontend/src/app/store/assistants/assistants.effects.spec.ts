/**
 * Effects da fatia ``assistants`` (SPEC-022): os mesmos cenarios que estavam
 * em nexus.effects.spec.ts (CT-136) e a escolha do assistente que assume
 * quando o ativo e excluido.
 */
import { Actions } from "@ngrx/effects";
import { Store } from "@ngrx/store";
import { Observable, Subject, of, throwError } from "rxjs";
import { describe, expect, it, vi } from "vitest";

import { AssistantsApiService } from "../../core/services/assistants-api.service";
import { documentsActions } from "../documents/documents.actions";
import { assistantsActions } from "./assistants.actions";
import { createAssistantEffect, deleteAssistantEffect, updateAssistantEffect } from "./assistants.effects";
import { initialAssistantsState } from "./assistants.reducer";

function collect<T>(source: Observable<T>): T[] {
  const received: T[] = [];
  source.subscribe((value) => received.push(value));
  return received;
}

function actionsOf(stream: Subject<unknown>): Actions {
  return new Actions(stream as Observable<never>);
}

function api(overrides: Record<string, unknown>): AssistantsApiService {
  return overrides as unknown as AssistantsApiService;
}

describe("updateAssistantEffect (CT-136, SPEC-017)", () => {
  const input = { name: "Novo", description: null, initial_prompt: "p" };
  const saved = {
    id: "a1",
    name: "Novo",
    description: null,
    initial_prompt: "p",
    created_at: "2026-10-29T00:00:00Z",
    groups: ["juridico"]
  };

  it("envia o PUT e devolve o assistente gravado", () => {
    const actions = new Subject<unknown>();
    const update = vi.fn().mockReturnValue(of(saved));
    const received = collect(updateAssistantEffect(actionsOf(actions), api({ updateAssistant: update })));
    actions.next(assistantsActions.updateAssistant({ assistantId: "a1", input }));
    expect(update).toHaveBeenCalledWith("a1", input);
    expect(received).toEqual([assistantsActions.updateAssistantSuccess({ assistant: saved })]);
  });

  it("traduz o code do 422 para portugues", () => {
    const actions = new Subject<unknown>();
    const update = vi.fn().mockReturnValue(
      throwError(() => ({
        status: 422,
        error: { detail: { code: "assistant_prompt_too_long", message: "too long" }, code: "assistant_prompt_too_long" }
      }))
    );
    const received = collect(updateAssistantEffect(actionsOf(actions), api({ updateAssistant: update })));
    actions.next(assistantsActions.updateAssistant({ assistantId: "a1", input }));
    expect(received[0]).toEqual(
      assistantsActions.updateAssistantFailure({ error: "O prompt pode ter até 4000 caracteres." })
    );
  });
});

describe("createAssistantEffect (CT-136, SPEC-017 item 4)", () => {
  it("mostra o erro da RN-51 em portugues na criacao", () => {
    const actions = new Subject<unknown>();
    const create = vi.fn().mockReturnValue(
      throwError(() => ({
        status: 422,
        error: {
          detail: { code: "assistant_name_required", message: "assistant name is required." },
          code: "assistant_name_required"
        }
      }))
    );
    const received = collect(createAssistantEffect(actionsOf(actions), api({ createAssistant: create })));
    actions.next(
      assistantsActions.createAssistant({
        name: "   ",
        description: null,
        initialPrompt: null,
        documentFiles: [],
        documentMetadata: {}
      })
    );
    expect(received).toEqual([
      assistantsActions.createAssistantFailure({ error: "Informe o nome do assistente." })
    ]);
  });
});

describe("deleteAssistantEffect (SPEC-022)", () => {
  const assistants = ["a1", "a2", "a3"].map((id) => ({
    id,
    name: id,
    description: null,
    initial_prompt: null,
    created_at: "2026-10-28T00:00:00Z"
  }));
  const store = {
    select: (selector: (value: unknown) => unknown) =>
      of(selector({ assistants: { ...initialAssistantsState, assistants } }))
  } as unknown as Store;

  it("informa o primeiro dos que sobram para assumir", () => {
    const actions = new Subject<unknown>();
    const remove = vi.fn(() => of(undefined));
    const received = collect(deleteAssistantEffect(actionsOf(actions), api({ deleteAssistant: remove }), store));
    actions.next(assistantsActions.deleteAssistant({ assistantId: "a1" }));
    actions.next(assistantsActions.deleteAssistant({ assistantId: "a2" }));
    expect(received).toEqual([
      assistantsActions.deleteAssistantSuccess({ assistantId: "a1", fallbackAssistantId: "a2" }),
      assistantsActions.deleteAssistantSuccess({ assistantId: "a2", fallbackAssistantId: "a1" })
    ]);
  });

  it("mostra a falha da API", () => {
    const actions = new Subject<unknown>();
    const remove = vi.fn(() => throwError(() => ({ error: { detail: "forbidden" } })));
    const received = collect(deleteAssistantEffect(actionsOf(actions), api({ deleteAssistant: remove }), store));
    actions.next(assistantsActions.deleteAssistant({ assistantId: "a1" }));
    expect(received).toEqual([assistantsActions.deleteAssistantFailure({ error: "forbidden" })]);
  });
});
