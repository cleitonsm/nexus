import { Injectable } from "@angular/core";
import { HttpClient, HttpParams } from "@angular/common/http";
import { Observable } from "rxjs";

import {
  DocumentAccess,
  IndexStatus,
  ReindexJob
} from "../../shared/models/nexus.models";

/** Documentos dos assistentes: envio, restrição por grupo, ciclo de vida e índice de busca: chamadas HTTP da fatia (SPEC-022, D2). */
@Injectable({ providedIn: "root" })
export class DocumentsApiService {
  private readonly baseUrl = "/api";

  constructor(private readonly http: HttpClient) {}

  listDocuments(assistantId: string): Observable<DocumentAccess[]> {
    return this.http.get<DocumentAccess[]>(
      `${this.baseUrl}/assistants/${assistantId}/documents`
    );
  }

  getIndexStatus(assistantId: string): Observable<IndexStatus> {
    return this.http.get<IndexStatus>(`${this.baseUrl}/assistants/${assistantId}/index-status`);
  }

  startReindex(assistantId: string): Observable<ReindexJob> {
    return this.http.post<ReindexJob>(`${this.baseUrl}/assistants/${assistantId}/reindex`, {});
  }

  setDocumentGroups(documentId: string, groups: string[]): Observable<DocumentAccess> {
    return this.http.put<DocumentAccess>(`${this.baseUrl}/documents/${documentId}/groups`, {
      groups
    });
  }

  uploadDocument(
    assistantId: string,
    file: File,
    metadata?: Record<string, string>,
    groups: string[] = []
  ): Observable<DocumentAccess> {
    const formData = new FormData();
    formData.set("file", file, file.name);
    if (metadata && Object.keys(metadata).length > 0) {
      formData.set("metadata", JSON.stringify(metadata));
    }
    // Restricao ja no envio (D8 da SPEC-004): os trechos nascem restritos.
    if (groups.length > 0) {
      formData.set("groups", JSON.stringify(groups));
    }
    return this.http.post<DocumentAccess>(
      `${this.baseUrl}/assistants/${assistantId}/documents`,
      formData
    );
  }

  getDocument(documentId: string): Observable<DocumentAccess> {
    return this.http.get<DocumentAccess>(`${this.baseUrl}/documents/${documentId}`);
  }

  deleteDocument(documentId: string): Observable<void> {
    return this.http.delete<void>(`${this.baseUrl}/documents/${documentId}`);
  }

  replaceDocument(documentId: string, file: File): Observable<DocumentAccess> {
    const formData = new FormData();
    formData.set("file", file, file.name);
    return this.http.put<DocumentAccess>(
      `${this.baseUrl}/documents/${documentId}/content`,
      formData
    );
  }

  reprocessDocument(documentId: string): Observable<DocumentAccess> {
    return this.http.post<DocumentAccess>(
      `${this.baseUrl}/documents/${documentId}/reprocess`,
      {}
    );
  }
}
