/**
 * Resumo do que mudou num evento de auditoria que nao e pergunta (RF-45),
 * na ordem: o que se tentou, o que mudou e como terminou (SPEC-022, extraido
 * da tela de auditoria).
 */
import { AuditEvent } from "../models/nexus.models";
import { assistantUpdateSummary } from "./assistant-update-summary";
import { removalReason } from "./removal-reason";

type AuditDetails = AuditEvent["details"];

export function auditSummary(event: AuditEvent, actionLabels: Readonly<Record<string, string>>): string {
  return [
    ...whatWasAttempted(event.details, actionLabels),
    ...whatChanged(event),
    ...howItEnded(event.details)
  ].join(" · ");
}

function whatWasAttempted(details: AuditDetails, actionLabels: Readonly<Record<string, string>>): string[] {
  const parts: string[] = [];
  if (typeof details["attempted_action"] === "string") {
    parts.push(`tentativa: ${actionLabels[details["attempted_action"]] ?? details["attempted_action"]}`);
  }
  const reason = removalReason(details["reason"]);
  if (reason) {
    parts.push(`motivo: ${reason}`);
  }
  if (typeof details["source_name"] === "string") {
    parts.push(`arquivo: ${details["source_name"]}`);
  }
  return parts;
}

function whatChanged(event: AuditEvent): string[] {
  const details = event.details;
  const parts = event.action === "assistant.updated" ? [...assistantUpdateSummary(details)] : [];
  if (Array.isArray(details["before"]) || Array.isArray(details["after"])) {
    parts.push(`grupos: ${groupList(details["before"])} → ${groupList(details["after"])}`);
  }
  return parts;
}

function howItEnded(details: AuditDetails): string[] {
  const parts: string[] = [];
  if (details["failed"] === true) {
    parts.push("falhou antes da resposta");
  }
  if (typeof details["removed"] === "number") {
    parts.push(`eventos removidos: ${details["removed"]}`);
  }
  if (details["fallback_used"] === true) {
    parts.push("sem resposta nos documentos");
  }
  return parts;
}

function groupList(value: unknown): string {
  const groups = Array.isArray(value)
    ? value.filter((item): item is string => typeof item === "string")
    : [];
  return groups.length > 0 ? groups.join(", ") : "nenhum";
}
