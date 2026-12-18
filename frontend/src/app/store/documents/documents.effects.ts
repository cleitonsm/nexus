import { inject } from "@angular/core";
import { Actions, createEffect, ofType } from "@ngrx/effects";
import { Store } from "@ngrx/store";
import {
  catchError,
  filter,
  map,
  mergeMap,
  of,
  scan,
  switchMap,
  takeUntil,
  timer,
  withLatestFrom
} from "rxjs";

import { DocumentsApiService } from "../../core/services/documents-api.service";
import { DOCUMENT_POLL_INTERVAL_MS, describeApiError, hasDocumentsInProgress } from "../../shared/documents/document-lifecycle";
import { INDEX_POLL_INTERVAL_MS, isReindexRunning } from "../../shared/documents/index-status";
import { selectActiveAssistantId } from "../conversations/conversations.selectors";
import { documentsActions } from "./documents.actions";

function resolveError(error: unknown): string {
  return describeApiError(error);
}

export const uploadDocumentEffect = createEffect(
  (actions$ = inject(Actions), api = inject(DocumentsApiService)) =>
    actions$.pipe(
      ofType(documentsActions.uploadDocument),
      mergeMap(({ assistantId, file, metadata, groups }) =>
        api.uploadDocument(assistantId, file, metadata, groups ?? []).pipe(
          map((document) => documentsActions.uploadDocumentSuccess({ document })),
          catchError((error) =>
            of(documentsActions.uploadDocumentFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const loadDocumentAccessEffect = createEffect(
  (actions$ = inject(Actions), api = inject(DocumentsApiService)) =>
    actions$.pipe(
      ofType(documentsActions.loadDocumentAccess),
      switchMap(({ assistantId }) =>
        api.listDocuments(assistantId).pipe(
          map((documents) =>
            documentsActions.loadDocumentAccessSuccess({ assistantId, documents })
          ),
          catchError((error) =>
            of(documentsActions.loadDocumentAccessFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const refreshDocumentAccessEffect = createEffect(
  (actions$ = inject(Actions)) =>
    actions$.pipe(
      ofType(
        documentsActions.uploadDocumentSuccess,
        documentsActions.replaceDocumentSuccess,
        documentsActions.reprocessDocumentSuccess
      ),
      map(({ document }) =>
        documentsActions.loadDocumentAccess({ assistantId: document.assistant_id })
      )
    ),
  { functional: true }
);

export const pollDocumentStatusEffect = createEffect(
  (actions$ = inject(Actions), store = inject(Store)) =>
    actions$.pipe(
      ofType(documentsActions.loadDocumentAccessSuccess),
      switchMap(({ assistantId, documents }) =>
        hasDocumentsInProgress(documents)
          ? timer(DOCUMENT_POLL_INTERVAL_MS).pipe(
              takeUntil(
                actions$.pipe(
                  ofType(documentsActions.stopDocumentPolling, documentsActions.loadDocumentAccess)
                )
              ),
              withLatestFrom(store.select(selectActiveAssistantId)),
              filter(([, activeAssistantId]) => activeAssistantId === assistantId),
              map(() => documentsActions.loadDocumentAccess({ assistantId, background: true }))
            )
          : of()
      )
    ),
  { functional: true }
);

export const loadIndexStatusEffect = createEffect(
  (actions$ = inject(Actions), api = inject(DocumentsApiService)) =>
    actions$.pipe(
      ofType(documentsActions.loadIndexStatus),
      switchMap(({ assistantId }) =>
        api.getIndexStatus(assistantId).pipe(
          map((status) => documentsActions.loadIndexStatusSuccess({ status })),
          catchError((error) =>
            of(documentsActions.loadIndexStatusFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const startReindexEffect = createEffect(
  (actions$ = inject(Actions), api = inject(DocumentsApiService)) =>
    actions$.pipe(
      ofType(documentsActions.startReindex),
      mergeMap(({ assistantId }) =>
        api.startReindex(assistantId).pipe(
          map((job) => documentsActions.startReindexSuccess({ job })),
          catchError((error) =>
            of(documentsActions.startReindexFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const pollIndexStatusEffect = createEffect(
  (actions$ = inject(Actions), store = inject(Store)) =>
    actions$.pipe(
      ofType(documentsActions.loadIndexStatusSuccess, documentsActions.startReindexSuccess),
      map((action) =>
        "job" in action
          ? { assistantId: action.job.assistant_id, running: action.job.status === "running" }
          : { assistantId: action.status.assistant_id, running: isReindexRunning(action.status) }
      ),
      switchMap(({ assistantId, running }) =>
        running
          ? timer(INDEX_POLL_INTERVAL_MS).pipe(
              takeUntil(
                actions$.pipe(ofType(documentsActions.stopDocumentPolling, documentsActions.loadIndexStatus))
              ),
              withLatestFrom(store.select(selectActiveAssistantId)),
              filter(([, activeAssistantId]) => activeAssistantId === assistantId),
              map(() => documentsActions.loadIndexStatus({ assistantId, background: true }))
            )
          : of()
      )
    ),
  { functional: true }
);

export const reloadDocumentsAfterReindexEffect = createEffect(
  (actions$ = inject(Actions)) =>
    actions$.pipe(
      ofType(documentsActions.loadIndexStatusSuccess),
      filter(({ status }) => status.last_reindex !== null),
      map(({ status }) => ({
        assistantId: status.assistant_id,
        jobId: status.last_reindex!.id,
        running: isReindexRunning(status)
      })),
      // So a transicao de "em andamento" para concluida ou falha dispara a recarga.
      scan(
        (previous, current) => ({
          ...current,
          finished: previous.jobId === current.jobId && previous.running && !current.running
        }),
        { assistantId: "", jobId: "", running: false, finished: false }
      ),
      filter(({ finished }) => finished),
      map(({ assistantId }) => documentsActions.loadDocumentAccess({ assistantId, background: true }))
    ),
  { functional: true }
);

export const deleteDocumentEffect = createEffect(
  (actions$ = inject(Actions), api = inject(DocumentsApiService)) =>
    actions$.pipe(
      ofType(documentsActions.deleteDocument),
      mergeMap(({ assistantId, documentId }) =>
        api.deleteDocument(documentId).pipe(
          map(() => documentsActions.deleteDocumentSuccess({ assistantId, documentId })),
          catchError((error) =>
            of(documentsActions.deleteDocumentFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const replaceDocumentEffect = createEffect(
  (actions$ = inject(Actions), api = inject(DocumentsApiService)) =>
    actions$.pipe(
      ofType(documentsActions.replaceDocument),
      mergeMap(({ documentId, file }) =>
        api.replaceDocument(documentId, file).pipe(
          map((document) => documentsActions.replaceDocumentSuccess({ document })),
          catchError((error) =>
            of(documentsActions.replaceDocumentFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const reprocessDocumentEffect = createEffect(
  (actions$ = inject(Actions), api = inject(DocumentsApiService)) =>
    actions$.pipe(
      ofType(documentsActions.reprocessDocument),
      mergeMap(({ documentId }) =>
        api.reprocessDocument(documentId).pipe(
          map((document) => documentsActions.reprocessDocumentSuccess({ document })),
          catchError((error) =>
            of(documentsActions.reprocessDocumentFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const setDocumentGroupsEffect = createEffect(
  (actions$ = inject(Actions), api = inject(DocumentsApiService)) =>
    actions$.pipe(
      ofType(documentsActions.setDocumentGroups),
      mergeMap(({ documentId, groups }) =>
        api.setDocumentGroups(documentId, groups).pipe(
          map((document) => documentsActions.setDocumentGroupsSuccess({ document })),
          catchError((error) =>
            of(documentsActions.setDocumentGroupsFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const documentsEffects = {
  uploadDocumentEffect,
  setDocumentGroupsEffect,
  loadDocumentAccessEffect,
  refreshDocumentAccessEffect,
  pollDocumentStatusEffect,
  loadIndexStatusEffect,
  startReindexEffect,
  pollIndexStatusEffect,
  reloadDocumentsAfterReindexEffect,
  deleteDocumentEffect,
  replaceDocumentEffect,
  reprocessDocumentEffect
};
