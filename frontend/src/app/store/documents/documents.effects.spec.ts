/**
 * Effects da fatia ``documents`` (SPEC-022): os mesmos cenarios que estavam em
 * nexus.effects.spec.ts (C16, D4, RNF-33).
 */
import { Actions } from "@ngrx/effects";
import { Store } from "@ngrx/store";
import { Observable, Subject, of, throwError } from "rxjs";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { DocumentsApiService } from "../../core/services/documents-api.service";
import { DOCUMENT_POLL_INTERVAL_MS } from "../../shared/documents/document-lifecycle";
import { DocumentAccess } from "../../shared/models/nexus.models";
import { documentsActions } from "./documents.actions";
import { pollDocumentStatusEffect, refreshDocumentAccessEffect, uploadDocumentEffect } from "./documents.effects";

function documentAccess(overrides: Partial<DocumentAccess> = {}): DocumentAccess {
  return {
    id: "d1",
    assistant_id: "a1",
    source_name: "ferias.md",
    created_at: "2026-10-14T10:00:00Z",
    chunk_count: 0,
    groups: [],
    status: "pendente",
    version: 1,
    failure_reason: null,
    size_bytes: 10,
    replaces_document_id: null,
    content_hash: "h",
    has_original: true,
    ...overrides
  };
}

function collect<T>(source: Observable<T>): T[] {
  const received: T[] = [];
  source.subscribe((value) => received.push(value));
  return received;
}

function actionsOf(stream: Subject<unknown>): Actions {
  return new Actions(stream as Observable<never>);
}

function api(overrides: Record<string, unknown>): DocumentsApiService {
  return overrides as unknown as DocumentsApiService;
}

function storeWithActive(assistantId: string | null): Store {
  const conversations = { activeAssistantId: assistantId };
  return {
    select: (selector: (state: unknown) => unknown) => of(selector({ conversations }))
  } as unknown as Store;
}

describe("uploadDocumentEffect (C16)", () => {
  it("envia todos os arquivos selecionados, sem cancelar os anteriores", () => {
    const stream = new Subject<unknown>();
    const subjects = new Map<string, Subject<DocumentAccess>>();
    const upload = vi.fn((_assistant: string, file: File) => {
      const subject = new Subject<DocumentAccess>();
      subjects.set(file.name, subject);
      return subject.asObservable();
    });
    const received = collect(uploadDocumentEffect(actionsOf(stream), api({ uploadDocument: upload })));

    for (const name of ["a.md", "b.md", "c.md"]) {
      stream.next(
        documentsActions.uploadDocument({ assistantId: "a1", file: new File(["x"], name), metadata: {} })
      );
    }
    expect(upload).toHaveBeenCalledTimes(3);

    subjects.get("c.md")!.next(documentAccess({ id: "c" }));
    subjects.get("a.md")!.next(documentAccess({ id: "a" }));
    subjects.get("b.md")!.next(documentAccess({ id: "b" }));
    expect(received.map((action) => (action as { document: DocumentAccess }).document.id)).toEqual([
      "c",
      "a",
      "b"
    ]);
  });

  it("trata 409 de arquivo duplicado como falha com mensagem legivel, sem afetar os outros", () => {
    const stream = new Subject<unknown>();
    const duplicate = {
      error: { detail: { code: "duplicate_document", source_name: "ferias.md" } },
      status: 409
    };
    const upload = vi.fn((_assistant: string, file: File) =>
      file.name === "dup.md" ? throwError(() => duplicate) : of(documentAccess({ id: file.name }))
    );
    const received = collect(uploadDocumentEffect(actionsOf(stream), api({ uploadDocument: upload })));

    stream.next(
      documentsActions.uploadDocument({ assistantId: "a1", file: new File(["x"], "dup.md"), metadata: {} })
    );
    stream.next(
      documentsActions.uploadDocument({ assistantId: "a1", file: new File(["x"], "ok.md"), metadata: {} })
    );

    expect(received).toHaveLength(2);
    expect(received[0].type).toBe(documentsActions.uploadDocumentFailure.type);
    expect((received[0] as { error: string }).error).toContain("já foi enviado");
    expect(received[1].type).toBe(documentsActions.uploadDocumentSuccess.type);
  });

  it("repassa os grupos informados e usa lista vazia quando nao ha", () => {
    const stream = new Subject<unknown>();
    const upload = vi.fn(() => of(documentAccess()));
    collect(uploadDocumentEffect(actionsOf(stream), api({ uploadDocument: upload })));
    const file = new File(["x"], "a.md");

    stream.next(documentsActions.uploadDocument({ assistantId: "a1", file, metadata: {}, groups: ["rh"] }));
    stream.next(documentsActions.uploadDocument({ assistantId: "a1", file, metadata: {} }));

    expect(upload.mock.calls[0][3]).toEqual(["rh"]);
    expect(upload.mock.calls[1][3]).toEqual([]);
  });
});

describe("refreshDocumentAccessEffect", () => {
  it("recarrega a lista do assistente do documento enviado", () => {
    const stream = new Subject<unknown>();
    const received = collect(refreshDocumentAccessEffect(actionsOf(stream)));
    stream.next(documentsActions.uploadDocumentSuccess({ document: documentAccess({ assistant_id: "a9" }) }));
    expect(received).toEqual([documentsActions.loadDocumentAccess({ assistantId: "a9" })]);
  });
});

describe("pollDocumentStatusEffect (D4, RNF-33)", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  const inProgress = documentAccess({ status: "processando" });
  const done = documentAccess({ status: "indexado" });

  it("consulta de novo a cada 3 s enquanto houver documento em andamento", () => {
    const stream = new Subject<unknown>();
    const received = collect(pollDocumentStatusEffect(actionsOf(stream), storeWithActive("a1")));

    stream.next(documentsActions.loadDocumentAccessSuccess({ assistantId: "a1", documents: [inProgress] }));
    vi.advanceTimersByTime(DOCUMENT_POLL_INTERVAL_MS - 1);
    expect(received).toHaveLength(0);
    vi.advanceTimersByTime(1);
    expect(received).toEqual([documentsActions.loadDocumentAccess({ assistantId: "a1", background: true })]);
  });

  it("nao consulta quando tudo terminou", () => {
    const stream = new Subject<unknown>();
    const received = collect(pollDocumentStatusEffect(actionsOf(stream), storeWithActive("a1")));
    stream.next(documentsActions.loadDocumentAccessSuccess({ assistantId: "a1", documents: [done] }));
    vi.advanceTimersByTime(DOCUMENT_POLL_INTERVAL_MS * 3);
    expect(received).toHaveLength(0);
  });

  it("para ao sair da tela (stopDocumentPolling)", () => {
    const stream = new Subject<unknown>();
    const received = collect(pollDocumentStatusEffect(actionsOf(stream), storeWithActive("a1")));
    stream.next(documentsActions.loadDocumentAccessSuccess({ assistantId: "a1", documents: [inProgress] }));
    vi.advanceTimersByTime(DOCUMENT_POLL_INTERVAL_MS - 100);
    stream.next(documentsActions.stopDocumentPolling());
    vi.advanceTimersByTime(DOCUMENT_POLL_INTERVAL_MS * 3);
    expect(received).toHaveLength(0);
  });

  it("nao consulta se outro assistente foi selecionado", () => {
    const stream = new Subject<unknown>();
    const received = collect(pollDocumentStatusEffect(actionsOf(stream), storeWithActive("outro")));
    stream.next(documentsActions.loadDocumentAccessSuccess({ assistantId: "a1", documents: [inProgress] }));
    vi.advanceTimersByTime(DOCUMENT_POLL_INTERVAL_MS * 2);
    expect(received).toHaveLength(0);
  });
});
