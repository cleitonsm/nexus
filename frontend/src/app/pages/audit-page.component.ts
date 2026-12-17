import { CommonModule } from "@angular/common";
import { Component, inject } from "@angular/core";
import { FormBuilder, ReactiveFormsModule } from "@angular/forms";
import { Store } from "@ngrx/store";

import { auditSummary } from "../shared/audit/audit-summary";
import { AuditEvent } from "../shared/models/nexus.models";
import { nexusActions } from "../store/nexus.actions";
import {
  selectAssistants,
  selectAuditEvents,
  selectError,
  selectLoadingState
} from "../store/nexus.selectors";
import { adminActions } from "../store/admin/admin.actions";

const ACTION_LABELS: Record<string, string> = {
  "auth.session_started": "Início de sessão",
  "access.denied": "Acesso negado",
  "chat.question": "Pergunta",
  "assistant.created": "Assistente criado",
  "assistant.updated": "Assistente alterado",
  "assistant.deleted": "Assistente excluído",
  "assistant.groups_changed": "Grupos do assistente alterados",
  "assistant.reindex_started": "Reindexação iniciada",
  "document.uploaded": "Documento enviado",
  "document.groups_changed": "Restrição de documento alterada",
  "llm_api_key.changed": "Chave do LLM alterada",
  "llm_api_key.tested": "Chave do LLM testada",
  "audit.consulted": "Auditoria consultada",
  "audit.purged": "Limpeza por retenção",
  "chat.rate_limited": "Pergunta bloqueada pelo limite de uso",
  "chat.prompt_injection_suspected": "Suspeita de injeção de prompt em documento",
  "feedback.submitted": "Resposta avaliada",
  "feedback.reviewed": "Avaliação revisada pelo curador",
  "feedback.consulted": "Avaliações consultadas",
  "feedback.exported": "Avaliações exportadas",
  "usage.consulted": "Consumo consultado",
  "usage.limits_changed": "Limites de uso alterados",
  "archived_conversation.consulted": "Conversas arquivadas consultadas",
  "archived_conversation.viewed": "Conversa arquivada lida",
  "archived_conversation.deleted": "Conversa arquivada excluída",
  "summary_document.uploaded": "Documento enviado ao resumidor",
  "summary_document.summarized": "Resumo gerado",
  "summary_document.deleted": "Documento do resumidor excluído"
};

/** Consulta da trilha de auditoria (UC-13). A trilha so e lida. */
@Component({
  selector: "app-audit-page",
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule],
  templateUrl: "./audit-page.component.html",
  host: { class: "flex-1 min-h-0 overflow-y-auto p-4 lg:p-6" }
})
export class AuditPageComponent {
  private readonly formBuilder = inject(FormBuilder);
  private readonly store = inject(Store);

  protected readonly events = this.store.selectSignal(selectAuditEvents);
  protected readonly assistants = this.store.selectSignal(selectAssistants);
  protected readonly loading = this.store.selectSignal(selectLoadingState);
  protected readonly error = this.store.selectSignal(selectError);
  protected readonly actions = Object.entries(ACTION_LABELS).map(([value, label]) => ({
    value,
    label
  }));

  protected readonly filters = this.formBuilder.nonNullable.group({
    userId: [""],
    action: [""],
    assistantId: [""],
    from: [""],
    to: [""]
  });

  constructor() {
    this.search();
  }

  protected search(): void {
    this.store.dispatch(adminActions.loadAuditEvents({ filters: this.filters.getRawValue() }));
  }

  protected clearFilters(): void {
    this.filters.reset();
    this.search();
  }

  protected actionLabel(event: AuditEvent): string {
    return ACTION_LABELS[event.action] ?? event.action;
  }

  protected userLabel(event: AuditEvent): string {
    const name = event.details["user_name"];
    return typeof name === "string" && name !== event.user_id
      ? `${name} (${event.user_id})`
      : event.user_id;
  }

  /** Documentos recuperados em uma pergunta; so nomes, nunca o texto. */
  protected retrievedDocuments(event: AuditEvent): string[] {
    const retrieved = event.details["retrieved_documents"];
    if (!Array.isArray(retrieved)) {
      return [];
    }
    const names = retrieved
      .map((item: unknown) => (item as { source_name?: unknown } | null)?.source_name)
      .filter((name): name is string => typeof name === "string" && name.length > 0);
    return [...new Set(names)];
  }

  /** Resumo do que mudou, para os eventos que nao sao perguntas. */
  protected summary(event: AuditEvent): string {
    return auditSummary(event, ACTION_LABELS);
  }

  protected clearError(): void {
    this.store.dispatch(nexusActions.clearError());
  }
}
