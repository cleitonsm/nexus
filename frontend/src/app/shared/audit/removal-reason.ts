/**
 * Motivo da exclusao de um documento do resumidor na auditoria (SPEC-018).
 * Codigo desconhecido aparece como veio; ausente nao gera texto.
 */
const REASONS: Record<string, string> = {
  conversation_deleted: "conversa excluída",
  expired: "prazo de retenção"
};

export function removalReason(value: unknown): string | null {
  if (typeof value !== "string" || !value.trim()) {
    return null;
  }
  return REASONS[value] ?? value;
}
