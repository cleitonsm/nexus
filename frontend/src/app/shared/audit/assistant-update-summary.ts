/**
 * Resumo do evento "assistant.updated" na trilha de auditoria (SPEC-017, D6).
 * Mostra os campos alterados, o nome antes e depois e, para a descricao e o
 * prompt, o tamanho com o inicio do SHA-256. Nunca o texto (RN-53).
 */

const FIELD_LABELS: Record<string, string> = {
  name: "nome",
  description: "descrição",
  initial_prompt: "prompt"
};

const HASH_PREFIX = 12;

export function assistantUpdateSummary(details: Record<string, unknown>): string[] {
  const changed = Array.isArray(details["changed_fields"])
    ? details["changed_fields"].filter((field): field is string => typeof field === "string")
    : [];
  if (changed.length === 0) {
    return [];
  }
  const parts = [`alterou: ${changed.map((field) => FIELD_LABELS[field] ?? field).join(", ")}`];
  if (changed.includes("name")) {
    parts.push(`nome: "${text(details["name_before"])}" → "${text(details["name_after"])}"`);
  }
  for (const field of ["description", "initial_prompt"]) {
    if (changed.includes(field)) {
      const before = digest(details[`${field}_before`]);
      const after = digest(details[`${field}_after`]);
      parts.push(`${FIELD_LABELS[field]}: ${before} → ${after}`);
    }
  }
  return parts;
}

function text(value: unknown): string {
  return typeof value === "string" ? value : "";
}

function digest(value: unknown): string {
  const data = (value ?? {}) as { length?: unknown; sha256?: unknown };
  const length = typeof data.length === "number" ? data.length : 0;
  if (length === 0 || typeof data.sha256 !== "string") {
    return "vazio";
  }
  return `${length} caracteres (sha256 ${data.sha256.slice(0, HASH_PREFIX)})`;
}
