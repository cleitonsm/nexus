import { describe, expect, it } from "vitest";

import { assistantUpdateSummary } from "./assistant-update-summary";

const PROMPT_HASH = "a".repeat(64);
const NEW_HASH = "b".repeat(64);

describe("assistantUpdateSummary (SPEC-017, D6)", () => {
  it("mostra campos, nome antes e depois e o digest do prompt, sem texto", () => {
    const parts = assistantUpdateSummary({
      changed_fields: ["name", "initial_prompt"],
      name_before: "Teste antigo",
      name_after: "Teste novo",
      description_before: { length: 10, sha256: "c".repeat(64) },
      description_after: { length: 10, sha256: "c".repeat(64) },
      initial_prompt_before: { length: 41, sha256: PROMPT_HASH },
      initial_prompt_after: { length: 20, sha256: NEW_HASH }
    });

    expect(parts).toEqual([
      "alterou: nome, prompt",
      'nome: "Teste antigo" → "Teste novo"',
      "prompt: 41 caracteres (sha256 aaaaaaaaaaaa) → 20 caracteres (sha256 bbbbbbbbbbbb)"
    ]);
  });

  it("descrição alterada sem mudar o nome não repete o nome", () => {
    const parts = assistantUpdateSummary({
      changed_fields: ["description"],
      name_before: "Igual",
      name_after: "Igual",
      description_before: { length: 0, sha256: null },
      description_after: { length: 8, sha256: NEW_HASH }
    });

    expect(parts).toEqual([
      "alterou: descrição",
      "descrição: vazio → 8 caracteres (sha256 bbbbbbbbbbbb)"
    ]);
  });

  it("prompt apagado aparece como vazio", () => {
    const parts = assistantUpdateSummary({
      changed_fields: ["initial_prompt"],
      initial_prompt_before: { length: 20, sha256: PROMPT_HASH },
      initial_prompt_after: { length: 0, sha256: null }
    });

    expect(parts).toEqual([
      "alterou: prompt",
      "prompt: 20 caracteres (sha256 aaaaaaaaaaaa) → vazio"
    ]);
  });

  it("evento de outro tipo ou sem campos alterados não gera resumo", () => {
    expect(assistantUpdateSummary({})).toEqual([]);
    expect(assistantUpdateSummary({ changed_fields: "name" })).toEqual([]);
  });
});
