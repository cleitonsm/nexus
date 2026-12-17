/**
 * Resposta em streaming (RF-58) e mensagens de erro do chat (RN-32).
 * Funcoes puras, sem Angular, para serem testadas com o Vitest.
 */
import { describeApiError } from "../documents/document-lifecycle";

export { ServerSentEventsReader, parseEventBlock } from "../models/server-sent-events";

/** Corpo de erro da API (429 do limite de uso, RN-32). */
interface UsageLimitBody {
  code: "usage_limit";
  window: "minute" | "day" | string;
  limit: number;
  retry_at: string;
}

/**
 * Mensagem de erro do chat. Com ``responseType: "text"`` o corpo chega como
 * texto; por isso ele e lido como JSON antes de virar mensagem.
 */
export function describeChatError(error: unknown, now: Date = new Date()): string {
  const body = errorBody(error);
  if (isUsageLimit(body)) {
    return describeUsageLimit(body, now);
  }
  if (body !== undefined) {
    return describeApiError({ error: body });
  }
  return describeApiError(error);
}

export function describeUsageLimit(body: UsageLimitBody, now: Date = new Date()): string {
  const window = body.window === "day" ? "por dia" : "por minuto";
  const retryAt = new Date(body.retry_at);
  const when = Number.isNaN(retryAt.getTime()) ? "mais tarde" : formatRetry(retryAt, now);
  return `Você atingiu o limite de ${body.limit} perguntas ${window}. Poderá perguntar novamente ${when}.`;
}

function formatRetry(retryAt: Date, now: Date): string {
  const time = retryAt.toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
  const sameDay = retryAt.toDateString() === now.toDateString();
  if (sameDay) {
    return `às ${time}`;
  }
  const date = retryAt.toLocaleDateString("pt-BR", { day: "2-digit", month: "2-digit" });
  return `em ${date}, às ${time}`;
}

function errorBody(error: unknown): unknown {
  if (typeof error !== "object" || error === null || !("error" in error)) {
    return undefined;
  }
  const body = (error as { error?: unknown }).error;
  if (typeof body === "string") {
    try {
      return JSON.parse(body);
    } catch {
      return { detail: body };
    }
  }
  return body;
}

function isUsageLimit(body: unknown): body is UsageLimitBody {
  return (
    typeof body === "object" &&
    body !== null &&
    (body as { code?: unknown }).code === "usage_limit"
  );
}
