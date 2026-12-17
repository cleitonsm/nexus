import { Injectable } from "@angular/core";
import { HttpClient, HttpParams } from "@angular/common/http";
import { Observable } from "rxjs";

import {
  AuditEvent,
  AuditFilters,
  Conversation,
  ConversationDetail,
  FeedbackReview,
  MessageFeedback,
  UsageLimits,
  UsageReport
} from "../../shared/models/nexus.models";

/** Telas administrativas: auditoria, consumo, conversas arquivadas e avaliações do curador: chamadas HTTP da fatia (SPEC-022, D2). */
@Injectable({ providedIn: "root" })
export class AdminApiService {
  private readonly baseUrl = "/api";

  constructor(private readonly http: HttpClient) {}

  listArchivedConversations(): Observable<Conversation[]> {
    return this.http.get<Conversation[]>(`${this.baseUrl}/admin/archived-conversations`);
  }

  getArchivedConversation(conversationId: string): Observable<ConversationDetail> {
    return this.http.get<ConversationDetail>(
      `${this.baseUrl}/admin/archived-conversations/${conversationId}`
    );
  }

  deleteArchivedConversation(conversationId: string): Observable<void> {
    return this.http.delete<void>(
      `${this.baseUrl}/admin/archived-conversations/${conversationId}`
    );
  }

  listAuditEvents(filters: AuditFilters): Observable<AuditEvent[]> {
    return this.http.get<AuditEvent[]>(`${this.baseUrl}/admin/audit-events`, {
      params: auditParams(filters)
    });
  }

  listFeedback(status: string, assistantId: string | null): Observable<MessageFeedback[]> {
    let params = new HttpParams().set("status", status);
    if (assistantId) {
      params = params.set("assistant_id", assistantId);
    }
    return this.http.get<MessageFeedback[]>(`${this.baseUrl}/feedback`, { params });
  }

  reviewFeedback(feedbackId: string, review: FeedbackReview): Observable<MessageFeedback> {
    return this.http.post<MessageFeedback>(
      `${this.baseUrl}/feedback/${feedbackId}/review`,
      review
    );
  }

  exportFeedback(assistantId: string): Observable<Blob> {
    return this.http.get(`${this.baseUrl}/feedback/export`, {
      params: new HttpParams().set("assistant_id", assistantId),
      responseType: "blob"
    });
  }

  getUsageReport(from: string | null, to: string | null): Observable<UsageReport> {
    let params = new HttpParams();
    if (from) {
      params = params.set("from", from);
    }
    if (to) {
      params = params.set("to", to);
    }
    return this.http.get<UsageReport>(`${this.baseUrl}/admin/usage`, { params });
  }

  getUsageLimits(): Observable<UsageLimits> {
    return this.http.get<UsageLimits>(`${this.baseUrl}/admin/usage-limits`);
  }

  saveUsageLimits(limits: UsageLimits): Observable<UsageLimits> {
    return this.http.put<UsageLimits>(`${this.baseUrl}/admin/usage-limits`, {
      per_minute: limits.per_minute,
      per_day: limits.per_day
    });
  }

}

/** So os filtros preenchidos viram parametros; as datas vao em ISO 8601. */
function auditParams(filters: AuditFilters): HttpParams {
  const entries: Record<string, string> = {
    user_id: filters.userId.trim(),
    action: filters.action.trim(),
    assistant_id: filters.assistantId.trim(),
    from: toIso(filters.from),
    to: toIso(filters.to)
  };
  let params = new HttpParams();
  for (const [name, value] of Object.entries(entries)) {
    if (value) {
      params = params.set(name, value);
    }
  }
  return params;
}

function toIso(localDateTime: string): string {
  if (!localDateTime.trim()) {
    return "";
  }
  const parsed = new Date(localDateTime);
  return Number.isNaN(parsed.getTime()) ? "" : parsed.toISOString();
}
