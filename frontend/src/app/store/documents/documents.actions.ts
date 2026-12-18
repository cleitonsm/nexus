import { createActionGroup, emptyProps, props } from "@ngrx/store";

import {
  DocumentAccess,
  IndexStatus,
  ReindexJob
} from "../../shared/models/nexus.models";

/** Documentos dos assistentes: envio, restrição por grupo, ciclo de vida e índice de busca (fatia propria desde a SPEC-022). */
export const documentsActions = createActionGroup({
  source: "Documents",
  events: {
    "Upload Document": props<{
      assistantId: string;
      file: File;
      metadata: Record<string, string>;
      /** Grupos a que o documento ja nasce restrito; vazio segue o assistente. */
      groups?: string[];
    }>(),
    "Upload Document Success": props<{ document: DocumentAccess }>(),
    "Upload Document Failure": props<{ error: string }>(),
    "Load Document Access": props<{ assistantId: string; background?: boolean }>(),
    "Load Document Access Success": props<{
      assistantId: string;
      documents: DocumentAccess[];
    }>(),
    "Load Document Access Failure": props<{ error: string }>(),
    "Set Document Groups": props<{ documentId: string; groups: string[] }>(),
    "Set Document Groups Success": props<{ document: DocumentAccess }>(),
    "Set Document Groups Failure": props<{ error: string }>(),
    "Stop Document Polling": emptyProps(),
    "Delete Document": props<{ assistantId: string; documentId: string }>(),
    "Delete Document Success": props<{ assistantId: string; documentId: string }>(),
    "Delete Document Failure": props<{ error: string }>(),
    "Replace Document": props<{ assistantId: string; documentId: string; file: File }>(),
    "Replace Document Success": props<{ document: DocumentAccess }>(),
    "Replace Document Failure": props<{ error: string }>(),
    "Reprocess Document": props<{ documentId: string }>(),
    "Reprocess Document Success": props<{ document: DocumentAccess }>(),
    "Reprocess Document Failure": props<{ error: string }>(),
    "Load Index Status": props<{ assistantId: string; background?: boolean }>(),
    "Load Index Status Success": props<{ status: IndexStatus }>(),
    "Load Index Status Failure": props<{ error: string }>(),
    "Start Reindex": props<{ assistantId: string }>(),
    "Start Reindex Success": props<{ job: ReindexJob }>(),
    "Start Reindex Failure": props<{ error: string }>()
  }
});
