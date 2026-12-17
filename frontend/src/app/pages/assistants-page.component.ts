import { CommonModule } from "@angular/common";
import { Component, DestroyRef, computed, effect, inject, signal } from "@angular/core";
import { Store } from "@ngrx/store";

import { parseGroups } from "../core/auth/access";
import {
  canReplace,
  canReprocess,
  formatBytes,
  isInProgress,
  orderWithVersions,
  pendingVersionOf,
  statusLabel
} from "../shared/documents/document-lifecycle";
import { canStartReindex, indexNotices } from "../shared/documents/index-status";
import { canEditAssistantProfile, canSeeAssistantLlm } from "../shared/assistants/assistant-profile";
import { AssistantLlmSettingsComponent } from "../features/assistants/assistant-llm-settings.component";
import { AssistantProfileSettingsComponent } from "../features/assistants/assistant-profile-settings.component";
import { AssistantRetrievalSettingsComponent } from "../features/assistants/assistant-retrieval-settings.component";
import { GroupPickerComponent } from "../shared/groups/group-picker.component";
import { DocumentAccess, DocumentStatus } from "../shared/models/nexus.models";
import { selectMenu } from "../store/auth.selectors";
import { llmConfigActions } from "../store/llm-config.actions";
import { selectLlmError, selectLlmNotice } from "../store/llm-config.selectors";
import { nexusActions } from "../store/nexus.actions";
import {
  selectActiveAssistantId,
  selectActiveDocumentAccess,
  selectActiveIndexStatus,
  selectAssistants,
  selectAvailableGroups,
  selectError,
  selectLoadingState
} from "../store/nexus.selectors";
import { documentsActions } from "../store/documents/documents.actions";
import { assistantsActions } from "../store/assistants/assistants.actions";

/**
 * Permissoes do assistente (administrador), documentos com seu estado e
 * restricao por grupo (curador e administrador). A API repete toda verificacao.
 *
 * O estado dos documentos e atualizado sem recarregar a pagina enquanto algum
 * estiver pendente ou processando (RNF-33, D4).
 */
@Component({
  selector: "app-assistants-page",
  standalone: true,
  imports: [
    CommonModule,
    GroupPickerComponent,
    AssistantLlmSettingsComponent,
    AssistantProfileSettingsComponent,
    AssistantRetrievalSettingsComponent
  ],
  templateUrl: "./assistants-page.component.html",
  host: { class: "flex-1 min-h-0 overflow-y-auto p-4 lg:p-6" }
})
export class AssistantsPageComponent {
  private readonly store = inject(Store);

  protected readonly assistants = this.store.selectSignal(selectAssistants);
  protected readonly activeAssistantId = this.store.selectSignal(selectActiveAssistantId);
  private readonly allDocuments = this.store.selectSignal(selectActiveDocumentAccess);
  /** Versao vigente seguida da nova versao em processamento (RN-28). */
  protected readonly documents = computed(() => orderWithVersions(this.allDocuments()));
  protected readonly loading = this.store.selectSignal(selectLoadingState);
  protected readonly error = this.store.selectSignal(selectError);
  protected readonly menu = this.store.selectSignal(selectMenu);
  /** SPEC-013: avisos das secoes de modelo e recuperacao. */
  protected readonly llmNotice = this.store.selectSignal(selectLlmNotice);
  protected readonly llmError = this.store.selectSignal(selectLlmError);
  /** Grupos do Keycloak para escolher (PC-D6); ``null``: campo de texto. */
  protected readonly availableGroups = this.store.selectSignal(selectAvailableGroups);
  /** Estado do indice de busca (RF-31) e avisos, inclusive o do BM25 (PC-D2). */
  protected readonly indexStatus = this.store.selectSignal(selectActiveIndexStatus);
  protected readonly indexNotices = computed(() => indexNotices(this.indexStatus()));
  protected readonly canStartReindex = computed(() => canStartReindex(this.indexStatus()));

  protected readonly activeAssistant = computed(
    () => this.assistants().find((assistant) => assistant.id === this.activeAssistantId()) ?? null
  );
  protected readonly assistantGroups = computed(() => this.activeAssistant()?.groups ?? []);
  /** SPEC-017 (D1, D2): card "Dados do assistente" para admin e curador dele. */
  protected readonly canEditProfile = computed(() =>
    canEditAssistantProfile(this.menu(), this.activeAssistant())
  );
  /** SPEC-018 (D3): o curador nao ve o card de LLM do resumidor (evita o 403). */
  protected readonly canSeeLlm = computed(() =>
    canSeeAssistantLlm(this.menu(), this.activeAssistant())
  );

  /** Grupos aplicados aos proximos arquivos enviados (D8). */
  protected readonly uploadGroups = signal("");

  /** Texto digitado e ainda nao salvo; a chave e o id do assistente ou do documento. */
  private readonly drafts = signal<Record<string, string>>({});

  /** Documento cuja exclusao aguarda confirmacao. */
  protected readonly confirmingDelete = signal<string | null>(null);

  protected readonly statusLabel = statusLabel;
  protected readonly formatBytes = formatBytes;
  protected readonly isInProgress = isInProgress;
  protected readonly canReprocess = canReprocess;

  constructor() {
    this.store.dispatch(assistantsActions.loadAvailableGroups());
    effect(() => {
      const assistantId = this.activeAssistantId();
      // SPEC-018 (RN-55): o resumidor nao tem base (a API responderia 409).
      if (assistantId && !this.activeAssistant()?.is_system) {
        this.store.dispatch(documentsActions.loadDocumentAccess({ assistantId }));
        this.store.dispatch(documentsActions.loadIndexStatus({ assistantId }));
      }
    });
    // A consulta periodica so existe com a tela aberta.
    inject(DestroyRef).onDestroy(() =>
      this.store.dispatch(documentsActions.stopDocumentPolling())
    );
  }

  protected canReplace(document: DocumentAccess): boolean {
    return canReplace(document, this.allDocuments());
  }

  protected hasPendingVersion(document: DocumentAccess): boolean {
    return pendingVersionOf(document, this.allDocuments()) !== null;
  }

  protected statusClass(status: DocumentStatus): string {
    switch (status) {
      case "indexado":
        return "bg-emerald-500/15 text-emerald-200";
      case "falhou":
        return "bg-rose-500/15 text-rose-200";
      case "processando":
        return "bg-sky-500/15 text-sky-200 animate-pulse";
      default:
        return "bg-slate-500/20 text-slate-200";
    }
  }

  protected askDelete(document: DocumentAccess): void {
    this.confirmingDelete.set(document.id);
  }

  protected cancelDelete(): void {
    this.confirmingDelete.set(null);
  }

  protected confirmDelete(document: DocumentAccess): void {
    this.confirmingDelete.set(null);
    this.store.dispatch(
      documentsActions.deleteDocument({
        assistantId: document.assistant_id,
        documentId: document.id
      })
    );
  }

  protected reprocess(document: DocumentAccess): void {
    this.store.dispatch(documentsActions.reprocessDocument({ documentId: document.id }));
  }

  protected onReplacementSelected(document: DocumentAccess, event: Event): void {
    const target = event.target as HTMLInputElement | null;
    const file = target?.files?.[0];
    if (file) {
      this.store.dispatch(
        documentsActions.replaceDocument({
          assistantId: document.assistant_id,
          documentId: document.id,
          file
        })
      );
    }
    if (target) {
      target.value = "";
    }
  }

  protected draft(id: string, saved: readonly string[]): string {
    return this.drafts()[id] ?? saved.join(", ");
  }

  protected onDraftChange(id: string, value: string): void {
    this.drafts.update((drafts) => ({ ...drafts, [id]: value }));
  }

  protected saveAssistantGroups(): void {
    const assistant = this.activeAssistant();
    if (!assistant || this.loading().assistantGroups) {
      return;
    }
    const groups = parseGroups(this.draft(assistant.id, this.assistantGroups()));
    this.store.dispatch(assistantsActions.setAssistantGroups({ assistantId: assistant.id, groups }));
    this.clearDraft(assistant.id);
  }

  protected saveDocumentGroups(document: DocumentAccess): void {
    if (this.loading().documentGroups) {
      return;
    }
    const groups = parseGroups(this.draft(document.id, document.groups));
    this.store.dispatch(documentsActions.setDocumentGroups({ documentId: document.id, groups }));
    this.clearDraft(document.id);
  }

  protected onFilesSelected(event: Event): void {
    const target = event.target as HTMLInputElement | null;
    const assistantId = this.activeAssistantId();
    if (!assistantId) {
      return;
    }
    const groups = parseGroups(this.uploadGroups());
    for (const file of Array.from(target?.files ?? [])) {
      this.store.dispatch(
        documentsActions.uploadDocument({ assistantId, file, metadata: {}, groups })
      );
    }
    if (target) {
      target.value = "";
    }
  }

  protected onUploadGroupsChange(value: string): void {
    this.uploadGroups.set(value);
  }

  protected startReindex(): void {
    const assistantId = this.activeAssistantId();
    if (!assistantId || !this.canStartReindex() || this.loading().startReindex) {
      return;
    }
    this.store.dispatch(documentsActions.startReindex({ assistantId }));
  }

  protected noticeClass(level: "warning" | "info" | "error"): string {
    switch (level) {
      case "error":
        return "border-rose-400/50 bg-rose-500/10 text-rose-200";
      case "info":
        return "border-sky-400/40 bg-sky-500/10 text-sky-100";
      default:
        return "border-amber-400/40 bg-amber-500/10 text-amber-100";
    }
  }

  protected clearError(): void {
    this.store.dispatch(nexusActions.clearError());
  }

  protected clearLlmFeedback(): void {
    this.store.dispatch(llmConfigActions.clearFeedback());
  }

  private clearDraft(id: string): void {
    this.drafts.update(({ [id]: _saved, ...rest }) => rest);
  }
}
