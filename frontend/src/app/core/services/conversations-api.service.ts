import { Injectable } from "@angular/core";
import { HttpClient, HttpEventType } from "@angular/common/http";
import { Observable, filter, mergeMap } from "rxjs";

import {
  ChatResponse,
  ChatStreamEvent,
  Conversation,
  ConversationDetail,
  FeedbackRating,
  MessageFeedback
} from "../../shared/models/nexus.models";
import { ServerSentEventsReader } from "../../shared/models/server-sent-events";

interface CreateConversationPayload {
  assistant_id: string;
}

interface ChatPayload {
  question: string;
  top_k: number;
}

interface InferAssistantPayload {
  question: string;
}

/** Conversas, chat, avaliacao por mensagem e inferencia do assistente (SPEC-022, D2). */
@Injectable({ providedIn: "root" })
export class ConversationsApiService {
  private readonly baseUrl = "/api";

  constructor(private readonly http: HttpClient) {}

  inferAssistant(question: string): Observable<{ assistant_id: string | null }> {
    const payload: InferAssistantPayload = { question };
    return this.http.post<{ assistant_id: string | null }>(
      `${this.baseUrl}/assistants/infer`,
      payload
    );
  }

  createConversation(payload: CreateConversationPayload): Observable<Conversation> {
    return this.http.post<Conversation>(`${this.baseUrl}/conversations`, payload);
  }

  deleteConversation(conversationId: string): Observable<void> {
    return this.http.delete<void>(`${this.baseUrl}/conversations/${conversationId}`);
  }

  getConversation(conversationId: string): Observable<ConversationDetail> {
    return this.http.get<ConversationDetail>(
      `${this.baseUrl}/conversations/${conversationId}`
    );
  }

  listAssistantConversations(assistantId: string): Observable<Conversation[]> {
    return this.http.get<Conversation[]>(
      `${this.baseUrl}/assistants/${assistantId}/conversations`
    );
  }

  sendChatMessage(conversationId: string, payload: ChatPayload): Observable<ChatResponse> {
    return this.http.post<ChatResponse>(
      `${this.baseUrl}/conversations/${conversationId}/chat`,
      payload
    );
  }

  /**
   * RF-58: Server-Sent Events lidos pelo progresso do HttpClient, para que o
   * interceptor de autenticacao continue valendo. Cada leitura entrega so os
   * eventos completos ainda nao vistos.
   */
  streamChatMessage(conversationId: string, payload: ChatPayload): Observable<ChatStreamEvent> {
    const reader = new ServerSentEventsReader();
    return this.http
      .post(`${this.baseUrl}/conversations/${conversationId}/chat/stream`, payload, {
        observe: "events",
        reportProgress: true,
        responseType: "text",
        headers: { Accept: "text/event-stream" }
      })
      .pipe(
        filter(
          (event) =>
            event.type === HttpEventType.DownloadProgress ||
            event.type === HttpEventType.Response
        ),
        mergeMap((event) =>
          event.type === HttpEventType.Response
            ? reader.finish(event.body ?? "")
            : reader.read((event as { partialText?: string }).partialText ?? "")
        )
      );
  }

  /** RF-61: so quem fez a pergunta avalia; a ultima avaliacao vale. */
  submitFeedback(
    messageId: string,
    rating: FeedbackRating,
    comment: string | null
  ): Observable<MessageFeedback> {
    return this.http.post<MessageFeedback>(`${this.baseUrl}/messages/${messageId}/feedback`, {
      rating,
      comment
    });
  }
}
