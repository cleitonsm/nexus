import { Injectable } from "@angular/core";
import { HttpClient, HttpParams } from "@angular/common/http";
import { Observable } from "rxjs";

import {
  Assistant,
  AssistantProfileInput
} from "../../shared/models/nexus.models";

interface CreateAssistantPayload {
  name: string;
  description: string | null;
  initial_prompt: string | null;
}

/** Assistentes: lista, criação, edição, exclusão e grupos de acesso: chamadas HTTP da fatia (SPEC-022, D2). */
@Injectable({ providedIn: "root" })
export class AssistantsApiService {
  private readonly baseUrl = "/api";

  constructor(private readonly http: HttpClient) {}

  setAssistantGroups(assistantId: string, groups: string[]): Observable<{ groups: string[] }> {
    return this.http.put<{ groups: string[] }>(
      `${this.baseUrl}/assistants/${assistantId}/groups`,
      { groups }
    );
  }

  listGroups(): Observable<string[]> {
    return this.http.get<string[]>(`${this.baseUrl}/groups`);
  }

  listAssistants(): Observable<Assistant[]> {
    return this.http.get<Assistant[]>(`${this.baseUrl}/assistants`);
  }

  createAssistant(payload: CreateAssistantPayload): Observable<Assistant> {
    return this.http.post<Assistant>(`${this.baseUrl}/assistants`, payload);
  }

  updateAssistant(assistantId: string, body: AssistantProfileInput): Observable<Assistant> {
    return this.http.put<Assistant>(
      `${this.baseUrl}/assistants/${encodeURIComponent(assistantId)}`,
      body
    );
  }

  deleteAssistant(assistantId: string): Observable<void> {
    return this.http.delete<void>(`${this.baseUrl}/assistants/${assistantId}`);
  }

  /** RF-48: a API responde 202 com o documento pendente; o worker o indexa. */
  /** RF-51: nova versao; a atual continua respondendo ate a nova ser indexada. */
  /** RF-54: reprocessa a partir do original guardado, sem novo envio. */
}
