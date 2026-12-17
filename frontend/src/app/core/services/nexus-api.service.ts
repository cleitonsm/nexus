import { Injectable } from "@angular/core";
import { HttpClient } from "@angular/common/http";
import { Observable } from "rxjs";

import {
  AssistantLlm,
  AssistantLlmInput,
  AssistantRetrieval,
  AssistantRetrievalInput,
  DefaultChangeImpact,
  LlmCredential,
  LlmCredentialInput,
  LlmCredentialList,
  LlmCredentialOption,
  LlmCredentialTestResult,
  SummarizerInfo,
  SummaryDocument
} from "../../shared/models/nexus.models";
import { SessionUser } from "../auth/auth.models";

@Injectable({ providedIn: "root" })
export class NexusApiService {
  private readonly baseUrl = "/api";

  constructor(private readonly http: HttpClient) {}

  getMe(): Observable<SessionUser> {
    return this.http.get<SessionUser>(`${this.baseUrl}/me`);
  }

  /** SPEC-018 (RF-119): finalidade e limites do resumidor. */
  getSummarizer(): Observable<SummarizerInfo> {
    return this.http.get<SummarizerInfo>(`${this.baseUrl}/summarizer`);
  }

  /** SPEC-018 (RF-114): documento pessoal da conversa (202, o worker processa). */
  uploadConversationDocument(conversationId: string, file: File): Observable<SummaryDocument> {
    const form = new FormData();
    form.append("file", file);
    return this.http.post<SummaryDocument>(
      `${this.baseUrl}/conversations/${conversationId}/document`,
      form
    );
  }

  getConversationDocument(conversationId: string): Observable<SummaryDocument> {
    return this.http.get<SummaryDocument>(
      `${this.baseUrl}/conversations/${conversationId}/document`
    );
  }

  /** SPEC-018 (RN-64): refaz so o resumo. */
  retrySummary(conversationId: string): Observable<SummaryDocument> {
    return this.http.post<SummaryDocument>(
      `${this.baseUrl}/conversations/${conversationId}/summary/retry`,
      {}
    );
  }

  // SPEC-013: credenciais de LLM (so administrador).
  listLlmCredentials(): Observable<LlmCredentialList> {
    return this.http.get<LlmCredentialList>(`${this.baseUrl}/admin/llm-credentials`);
  }

  createLlmCredential(input: LlmCredentialInput): Observable<LlmCredential> {
    return this.http.post<LlmCredential>(`${this.baseUrl}/admin/llm-credentials`, input);
  }

  updateLlmCredential(id: string, input: LlmCredentialInput): Observable<LlmCredential> {
    const { make_default: _ignored, ...payload } = input;
    return this.http.put<LlmCredential>(
      `${this.baseUrl}/admin/llm-credentials/${encodeURIComponent(id)}`,
      payload
    );
  }

  deleteLlmCredential(id: string): Observable<void> {
    return this.http.delete<void>(
      `${this.baseUrl}/admin/llm-credentials/${encodeURIComponent(id)}`
    );
  }

  setDefaultLlmCredential(id: string): Observable<LlmCredential> {
    return this.http.post<LlmCredential>(
      `${this.baseUrl}/admin/llm-credentials/${encodeURIComponent(id)}/default`,
      {}
    );
  }

  getDefaultChangeImpact(id: string, modelNames: string[] | null): Observable<DefaultChangeImpact> {
    return this.http.post<DefaultChangeImpact>(
      `${this.baseUrl}/admin/llm-credentials/${encodeURIComponent(id)}/impact`,
      { model_names: modelNames }
    );
  }

  testLlmCredential(id: string, model: string | null): Observable<LlmCredentialTestResult> {
    return this.http.post<LlmCredentialTestResult>(
      `${this.baseUrl}/admin/llm-credentials/${encodeURIComponent(id)}/test`,
      { model }
    );
  }

  listLlmCredentialOptions(): Observable<LlmCredentialOption[]> {
    return this.http.get<LlmCredentialOption[]>(`${this.baseUrl}/llm-credentials/options`);
  }

  // SPEC-013: modelo e recuperacao do assistente.
  getAssistantLlm(assistantId: string): Observable<AssistantLlm> {
    return this.http.get<AssistantLlm>(
      `${this.baseUrl}/assistants/${encodeURIComponent(assistantId)}/llm`
    );
  }

  saveAssistantLlm(assistantId: string, input: AssistantLlmInput): Observable<AssistantLlm> {
    return this.http.put<AssistantLlm>(
      `${this.baseUrl}/assistants/${encodeURIComponent(assistantId)}/llm`,
      input
    );
  }

  getAssistantRetrieval(assistantId: string): Observable<AssistantRetrieval> {
    return this.http.get<AssistantRetrieval>(
      `${this.baseUrl}/assistants/${encodeURIComponent(assistantId)}/retrieval-settings`
    );
  }

  saveAssistantRetrieval(
    assistantId: string,
    input: AssistantRetrievalInput
  ): Observable<AssistantRetrieval> {
    return this.http.put<AssistantRetrieval>(
      `${this.baseUrl}/assistants/${encodeURIComponent(assistantId)}/retrieval-settings`,
      input
    );
  }
}
