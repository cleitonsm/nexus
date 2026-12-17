import { describe, expect, it } from "vitest";

import { AuditEvent } from "../models/nexus.models";
import { auditSummary } from "./audit-summary";

const LABELS = { "document.deleted": "Documento excluído" };

function event(action: string, details: Record<string, unknown>): AuditEvent {
  return {
    id: "e1",
    occurred_at: "2026-12-17T12:00:00Z",
    user_id: "ana",
    action,
    resource_type: "document",
    resource_id: "d1",
    details
  };
}

describe("auditSummary (SPEC-022, extraído da tela de auditoria)", () => {
  it("junta as partes na ordem da tela", () => {
    const text = auditSummary(
      event("access.denied", {
        attempted_action: "document.deleted",
        reason: "expired",
        source_name: "politica.pdf",
        before: ["rh"],
        after: [],
        failed: true,
        removed: 3,
        fallback_used: true
      }),
      LABELS
    );
    expect(text).toBe(
      "tentativa: Documento excluído · motivo: prazo de retenção · arquivo: politica.pdf · " +
        "grupos: rh → nenhum · falhou antes da resposta · eventos removidos: 3 · sem resposta nos documentos"
    );
  });

  it("usa o código da ação quando não há rótulo e ignora tipos inesperados", () => {
    expect(auditSummary(event("x", { attempted_action: "outra.acao", removed: "3", failed: "sim" }), LABELS)).toBe(
      "tentativa: outra.acao"
    );
  });

  it("evento sem detalhes não tem resumo", () => {
    expect(auditSummary(event("conversation.created", {}), LABELS)).toBe("");
  });

  it("assistant.updated traz os campos alterados antes dos grupos", () => {
    const text = auditSummary(
      event("assistant.updated", { changed_fields: ["name"], name_before: "A", name_after: "B", after: ["ti"] }),
      LABELS
    );
    expect(text.split(" · ").slice(1)).toEqual(['nome: "A" → "B"', "grupos: nenhum → ti"]);
    expect(text.startsWith("alterou: ")).toBe(true);
  });
});
