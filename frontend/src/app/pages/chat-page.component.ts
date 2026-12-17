import { CommonModule } from "@angular/common";
import {
  AfterViewChecked,
  Component,
  ElementRef,
  OnDestroy,
  ViewChild,
  computed,
  effect,
  inject,
  signal,
  untracked
} from "@angular/core";
import { FormBuilder, ReactiveFormsModule, Validators } from "@angular/forms";
import { Store } from "@ngrx/store";

import { ChatMessage, Citation, FeedbackRating } from "../shared/models/nexus.models";
import { HomeAssistantsDialogComponent } from "../features/home/home-assistants-dialog.component";
import { MarkdownPipe } from "../shared/pipes/markdown.pipe";
import {
  canAttach,
  canRetrySummary,
  canShowSummary,
  isFinalStage,
  isSummarizer,
  stageHint,
  stageLabel,
  validateSummaryFile
} from "../shared/summarizer/summarizer";
import { summarizerActions } from "../store/summarizer.actions";
import {
  selectSummarizerError,
  selectSummarizerInfo,
  selectSummarizerUploading,
  selectSummarizerUploadingName,
  selectSummaryDocuments
} from "../store/summarizer.selectors";
import { selectMenu } from "../store/auth.selectors";
import { homeActions } from "../store/home/home.actions";
import { nexusActions } from "../store/nexus.actions";
import {
  selectActiveAssistantId,
  selectAssistants,
  selectCurrentCitationsByMessage,
  selectCurrentChatStream,
  selectCurrentConversationId,
  selectCurrentMessages,
  selectError,
  selectFeedbackByMessage,
  selectHomeAssistantsDialog,
  selectHomeCards,
  selectInferAssistantError,
  selectLoadingState
} from "../store/nexus.selectors";
import { assistantsActions } from "../store/assistants/assistants.actions";

/** Comentario opcional da avaliacao (RF-61); o mesmo limite da API. */
export const FEEDBACK_COMMENT_MAX = 1000;

@Component({
  selector: "app-chat-page",
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, MarkdownPipe, HomeAssistantsDialogComponent],
  templateUrl: "./chat-page.component.html",
  host: { class: "flex-1 min-h-0 flex flex-col overflow-hidden" }
})
export class ChatPageComponent implements AfterViewChecked, OnDestroy {
  @ViewChild("messagesContainer") private messagesContainer!: ElementRef<HTMLDivElement>;
  @ViewChild("chatTextarea") private chatTextarea!: ElementRef<HTMLTextAreaElement>;

  private readonly formBuilder = inject(FormBuilder);
  private readonly store = inject(Store);

  private pendingScroll = false;

  protected readonly assistants = this.store.selectSignal(selectAssistants);
  protected readonly activeAssistantId = this.store.selectSignal(selectActiveAssistantId);
  protected readonly currentConversationId = this.store.selectSignal(selectCurrentConversationId);
  protected readonly messages = this.store.selectSignal(selectCurrentMessages);
  protected readonly citationsByMessage = this.store.selectSignal(selectCurrentCitationsByMessage);
  /** Fonte aberta no painel: um clique abre, outro clique na mesma fecha. */
  protected readonly openCitation = signal<{ messageId: string; number: number } | null>(null);
  protected readonly loading = this.store.selectSignal(selectLoadingState);
  /** So o administrador cria assistentes (RN-21). */
  protected readonly menu = this.store.selectSignal(selectMenu);
  protected readonly isInferring = computed(() => this.loading().inferAssistant);
  protected readonly inferAssistantError = this.store.selectSignal(selectInferAssistantError);
  protected readonly hasAssistants = computed(() => this.assistants().length > 0);
  /** SPEC-016 (RF-104): acesso rapido do usuario, padrao primeiro. */
  protected readonly homeCards = this.store.selectSignal(selectHomeCards);
  protected readonly topAssistants = computed(() => this.homeCards().assistants);
  protected readonly homeDialog = this.store.selectSignal(selectHomeAssistantsDialog);

  /** Resposta em streaming (RF-58): pergunta exibida e texto parcial. */
  protected readonly chatStream = this.store.selectSignal(selectCurrentChatStream);
  protected readonly feedbackByMessage = this.store.selectSignal(selectFeedbackByMessage);
  protected readonly error = this.store.selectSignal(selectError);
  /** Avaliacao "nao util" sendo escrita: comentario antes do envio. */
  protected readonly feedbackDraft = signal<{ messageId: string; comment: string } | null>(null);
  protected readonly feedbackCommentMax = FEEDBACK_COMMENT_MAX;

  protected readonly hasInteracted = computed(
    () =>
      this.messages().length > 0 ||
      this.loading().sendChat ||
      this.chatStream() !== null ||
      // SPEC-018: com documento (ou envio em andamento) a tela ja e uma conversa.
      (this.isSummarizerActive() &&
        (this.currentDocument() !== null || this.uploadingName() !== null))
  );

  protected readonly activeAssistant = computed(() =>
    this.assistants().find((assistant) => assistant.id === this.activeAssistantId()) ?? null
  );

  /** SPEC-018: resumidor de documentos (RF-113 a RF-119). */
  protected readonly summarizerInfo = this.store.selectSignal(selectSummarizerInfo);
  protected readonly summaryDocuments = this.store.selectSignal(selectSummaryDocuments);
  protected readonly uploadingDocument = this.store.selectSignal(selectSummarizerUploading);
  protected readonly uploadingName = this.store.selectSignal(selectSummarizerUploadingName);
  protected readonly summarizerError = this.store.selectSignal(selectSummarizerError);
  protected readonly localFileError = signal<string | null>(null);
  protected readonly dragging = signal(false);
  protected readonly isSummarizerActive = computed(() => isSummarizer(this.activeAssistant()));
  /** Documento da conversa atual; ``null`` sem conversa ou sem documento. */
  protected readonly currentDocument = computed(() => {
    const conversationId = this.currentConversationId();
    return conversationId ? (this.summaryDocuments()[conversationId] ?? null) : null;
  });
  protected readonly canAttachDocument = computed(
    () => this.isSummarizerActive() && canAttach(this.currentDocument()) && !this.uploadingDocument()
  );
  /** D38: boas-vindas so na conversa vazia do resumidor, sem documento. */
  protected readonly showSummarizerWelcome = computed(
    () =>
      this.isSummarizerActive() &&
      !this.currentDocument() &&
      this.uploadingName() === null &&
      this.messages().length === 0
  );
  protected readonly stageLabel = stageLabel;
  protected readonly stageHint = stageHint;
  protected readonly canRetrySummary = canRetrySummary;
  protected readonly canShowSummary = canShowSummary;
  protected readonly isFinalStage = isFinalStage;

  protected readonly chatForm = this.formBuilder.nonNullable.group({
    question: ["", [Validators.required]]
  });

  ngAfterViewChecked(): void {
    if (this.pendingScroll) {
      const el = this.messagesContainer?.nativeElement;
      if (el) el.scrollTop = el.scrollHeight;
      this.pendingScroll = false;
    }
  }

  constructor() {
    effect(() => {
      const conversationId = this.currentConversationId();
      if (!conversationId) {
        return;
      }
      this.store.dispatch(nexusActions.loadConversation({ conversationId }));
    });
    effect(() => {
      // SPEC-018: finalidade e limites, uma vez, quando o resumidor e usado.
      if (this.isSummarizerActive() && this.summarizerInfo() === null) {
        untracked(() => this.store.dispatch(summarizerActions.loadInfo()));
      }
    });
    effect(() => {
      // RF-115: o documento da conversa do resumidor, ao abrir a conversa.
      const conversationId = this.currentConversationId();
      if (!this.isSummarizerActive() || !conversationId) {
        return;
      }
      if (untracked(() => this.summaryDocuments())[conversationId] === undefined) {
        untracked(() => this.store.dispatch(summarizerActions.loadDocument({ conversationId })));
      }
    });
    effect(() => {
      this.messages();
      this.loading().sendChat;
      this.chatStream();
      this.pendingScroll = true;
    });
  }

  protected onTextareaKeydown(event: KeyboardEvent): void {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      this.sendQuestion();
    }
  }

  protected autoResize(event: Event): void {
    const textarea = event.target as HTMLTextAreaElement;
    this.resizeTextarea(textarea);
  }

  private resizeTextarea(textarea: HTMLTextAreaElement): void {
    const maxHeight = 262;
    textarea.style.height = "auto";
    const newHeight = Math.min(textarea.scrollHeight, maxHeight);
    textarea.style.height = `${newHeight}px`;
    if (textarea.scrollHeight > maxHeight) {
      textarea.classList.add("is-overflowing");
    } else {
      textarea.classList.remove("is-overflowing");
    }
  }

  private resetTextareaHeight(): void {
    const textarea = this.chatTextarea?.nativeElement;
    if (textarea) {
      textarea.style.height = "auto";
      textarea.classList.remove("is-overflowing");
    }
  }

  protected sendQuestion(): void {
    if (this.chatForm.invalid) {
      this.chatForm.markAllAsTouched();
      return;
    }
    const conversationId = this.currentConversationId();
    const assistantId = this.activeAssistantId();
    if (!assistantId && this.hasAssistants()) {
      const question = this.chatForm.controls.question.value.trim();
      if (!question) {
        return;
      }
      this.store.dispatch(
        nexusActions.inferAssistantAndSend({
          question,
          topK: 4
        })
      );
      this.chatForm.reset({ question: "" });
      this.resetTextareaHeight();
      return;
    }
    if (!assistantId) {
      return;
    }
    const question = this.chatForm.controls.question.value.trim();
    if (!question) {
      return;
    }

    this.store.dispatch(
      nexusActions.sendChatQuestion({
        assistantId,
        conversationId,
        question,
        topK: 4
      })
    );
    this.chatForm.reset({ question: "" });
    this.resetTextareaHeight();
  }

  /** D7: clipe no campo de mensagem. */
  protected onFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    input.value = "";
    if (file) {
      this.attachDocument(file);
    }
  }

  protected onDragOver(event: DragEvent): void {
    if (this.canAttachDocument()) {
      event.preventDefault();
      this.dragging.set(true);
    }
  }

  protected onDragLeave(): void {
    this.dragging.set(false);
  }

  /** D7: arrastar e soltar sobre o campo de mensagem. */
  protected onDrop(event: DragEvent): void {
    this.dragging.set(false);
    if (!this.canAttachDocument()) {
      return;
    }
    event.preventDefault();
    const file = event.dataTransfer?.files?.[0];
    if (file) {
      this.attachDocument(file);
    }
  }

  private attachDocument(file: File): void {
    const assistantId = this.activeAssistantId();
    if (!assistantId || !this.canAttachDocument()) {
      return;
    }
    const problem = validateSummaryFile(file, this.summarizerInfo());
    this.localFileError.set(problem);
    if (problem) {
      return;
    }
    this.store.dispatch(
      summarizerActions.uploadDocument({
        conversationId: this.currentConversationId(),
        assistantId,
        file
      })
    );
  }

  /** D31: "Resumir" mostra de novo o resumo gravado, sem LLM (RNF-37). */
  protected showSummary(): void {
    const assistantId = this.activeAssistantId();
    if (!assistantId || this.loading().sendChat) {
      return;
    }
    this.store.dispatch(
      nexusActions.sendChatQuestion({
        assistantId,
        conversationId: this.currentConversationId(),
        question: "Resumir",
        topK: 4
      })
    );
  }

  /** RN-64: refaz so o resumo. */
  protected retrySummary(): void {
    const conversationId = this.currentConversationId();
    if (conversationId) {
      this.store.dispatch(summarizerActions.retrySummary({ conversationId }));
    }
  }

  protected dismissSummarizerError(): void {
    this.localFileError.set(null);
    this.store.dispatch(summarizerActions.clearError());
  }

  protected toggleCitation(messageId: string, citation: Citation): void {
    const current = this.openCitation();
    const isOpen = current?.messageId === messageId && current.number === citation.number;
    this.openCitation.set(isOpen ? null : { messageId, number: citation.number });
  }

  protected isCitationOpen(messageId: string, citation: Citation): boolean {
    const current = this.openCitation();
    return current?.messageId === messageId && current.number === citation.number;
  }

  protected openCitationOf(messageId: string): Citation | null {
    const current = this.openCitation();
    if (current?.messageId !== messageId) {
      return null;
    }
    return (
      this.citationsByMessage()[messageId]?.find((item) => item.number === current.number) ?? null
    );
  }

  protected feedbackOf(message: ChatMessage): FeedbackRating | null {
    return this.feedbackByMessage()[message.id]?.rating ?? null;
  }

  protected feedbackError(message: ChatMessage): string | null {
    return this.feedbackByMessage()[message.id]?.error ?? null;
  }

  protected markUseful(message: ChatMessage): void {
    this.feedbackDraft.set(null);
    this.sendFeedback(message.id, "util", null);
  }

  /** "Nao util" abre o comentario; o envio avisa que o curador vera a conversa. */
  protected openNegativeFeedback(message: ChatMessage): void {
    this.feedbackDraft.set({ messageId: message.id, comment: "" });
  }

  protected updateFeedbackComment(event: Event): void {
    const draft = this.feedbackDraft();
    if (draft) {
      const comment = (event.target as HTMLTextAreaElement).value.slice(0, FEEDBACK_COMMENT_MAX);
      this.feedbackDraft.set({ ...draft, comment });
    }
  }

  protected sendNegativeFeedback(): void {
    const draft = this.feedbackDraft();
    if (!draft) {
      return;
    }
    this.sendFeedback(draft.messageId, "nao_util", draft.comment.trim() || null);
    this.feedbackDraft.set(null);
  }

  protected cancelNegativeFeedback(): void {
    this.feedbackDraft.set(null);
  }

  private sendFeedback(messageId: string, rating: FeedbackRating, comment: string | null): void {
    if (this.feedbackByMessage()[messageId]?.sending) {
      return;
    }
    this.store.dispatch(nexusActions.submitFeedback({ messageId, rating, comment }));
  }

  /** D13: para a resposta em andamento; a pergunta continua na conversa. */
  protected stopAnswer(): void {
    if (this.chatStream()) {
      this.store.dispatch(nexusActions.cancelChatStream());
    }
  }

  /** Sair do chat com uma resposta em andamento encerra o streaming (D13). */
  ngOnDestroy(): void {
    this.stopAnswer();
  }

  protected clearError(): void {
    this.store.dispatch(nexusActions.clearError());
  }

  protected openCreateAssistantModal(): void {
    if (!this.menu().manageAssistants) {
      return;
    }
    this.store.dispatch(assistantsActions.openCreateAssistantModal());
  }

  protected openHomeAssistantsDialog(): void {
    this.store.dispatch(homeActions.openHomeAssistantsDialog());
  }

  protected closeHomeAssistantsDialog(): void {
    this.store.dispatch(homeActions.closeHomeAssistantsDialog());
  }

  protected saveHomeAssistants(choice: { assistantIds: string[]; defaultAssistantId: string }): void {
    this.store.dispatch(homeActions.saveHomeAssistants(choice));
  }

  protected selectAssistantCard(assistantId: string): void {
    this.store.dispatch(nexusActions.selectAssistant({ assistantId }));
  }

  protected dismissInferError(): void {
    this.store.dispatch(nexusActions.clearInferAssistantError());
  }
}
