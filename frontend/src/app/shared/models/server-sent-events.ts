/**
 * Leitura da resposta em streaming (RF-58), em ``shared/models`` para o
 * ``core`` poder usar sem depender de outra pasta de ``shared`` (SPEC-022, D3).
 * Funcoes puras, sem Angular, para serem testadas com o Vitest.
 */
import { ChatResponse, ChatStreamEvent, UNEXPECTED_ERROR } from "./nexus.models";

/**
 * Le o texto acumulado da resposta (``partialText`` do HttpClient) e devolve
 * so os eventos completos ainda nao entregues. Um evento termina numa linha
 * em branco; o resto fica para a proxima leitura.
 */
export class ServerSentEventsReader {
  private consumed = 0;

  read(accumulated: string): ChatStreamEvent[] {
    const pending = accumulated.slice(this.consumed);
    const lastBreak = pending.lastIndexOf("\n\n");
    if (lastBreak < 0) {
      return [];
    }
    this.consumed += lastBreak + 2;
    return parseBlocks(pending.slice(0, lastBreak));
  }

  /**
   * Fim da resposta: entrega tambem o ultimo evento, mesmo sem a linha em
   * branco final (fix-6). Depois disso o leitor nao entrega mais nada.
   */
  finish(accumulated: string): ChatStreamEvent[] {
    const pending = accumulated.slice(this.consumed);
    this.consumed = accumulated.length;
    return parseBlocks(pending);
  }
}

function parseBlocks(text: string): ChatStreamEvent[] {
  return text
    .split("\n\n")
    .filter((block) => block.trim().length > 0)
    .map(parseEventBlock)
    .filter((event): event is ChatStreamEvent => event !== null);
}

export function parseEventBlock(block: string): ChatStreamEvent | null {
  let name = "message";
  const data: string[] = [];
  for (const line of block.split("\n")) {
    if (line.startsWith(":")) {
      continue;
    }
    const separator = line.indexOf(":");
    const field = separator < 0 ? line : line.slice(0, separator);
    const value = separator < 0 ? "" : line.slice(separator + 1).replace(/^ /, "");
    if (field === "event") {
      name = value;
    } else if (field === "data") {
      data.push(value);
    }
  }
  if (data.length === 0) {
    return null;
  }
  let payload: unknown;
  try {
    payload = JSON.parse(data.join("\n"));
  } catch {
    return null;
  }
  return toEvent(name, payload);
}

function toEvent(name: string, payload: unknown): ChatStreamEvent | null {
  if (typeof payload !== "object" || payload === null) {
    return null;
  }
  const body = payload as Record<string, unknown>;
  switch (name) {
    case "delta":
    case "replace":
      return { kind: name, text: String(body["text"] ?? "") };
    case "done":
      return { kind: "done", response: payload as ChatResponse };
    case "error":
      return {
        kind: "error",
        status: Number(body["status"] ?? 500),
        detail: String(body["detail"] ?? UNEXPECTED_ERROR)
      };
    default:
      return null;
  }
}
