import { inject } from "@angular/core";
import { Actions, createEffect, ofType } from "@ngrx/effects";
import { catchError, map, mergeMap, of, switchMap } from "rxjs";

import { AdminApiService } from "../../core/services/admin-api.service";
import { describeApiError } from "../../shared/documents/document-lifecycle";
import { adminActions } from "./admin.actions";

function resolveError(error: unknown): string {
  return describeApiError(error);
}

export const loadCuratorFeedbackEffect = createEffect(
  (actions$ = inject(Actions), api = inject(AdminApiService)) =>
    actions$.pipe(
      ofType(adminActions.loadCuratorFeedback),
      switchMap(({ status, assistantId }) =>
        api.listFeedback(status, assistantId).pipe(
          map((items) => adminActions.loadCuratorFeedbackSuccess({ items })),
          catchError((error) =>
            of(adminActions.loadCuratorFeedbackFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const reviewFeedbackEffect = createEffect(
  (actions$ = inject(Actions), api = inject(AdminApiService)) =>
    actions$.pipe(
      ofType(adminActions.reviewFeedback),
      mergeMap(({ feedbackId, review }) =>
        api.reviewFeedback(feedbackId, review).pipe(
          map((feedback) => adminActions.reviewFeedbackSuccess({ feedback })),
          catchError((error) =>
            of(adminActions.reviewFeedbackFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const exportFeedbackEffect = createEffect(
  (actions$ = inject(Actions), api = inject(AdminApiService)) =>
    actions$.pipe(
      ofType(adminActions.exportFeedback),
      switchMap(({ assistantId }) =>
        api.exportFeedback(assistantId).pipe(
          map((blob) => {
            saveBlob(blob, `feedback-${assistantId}.jsonl`);
            return adminActions.exportFeedbackSuccess();
          }),
          catchError((error) =>
            of(adminActions.exportFeedbackFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

function saveBlob(blob: Blob, fileName: string): void {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = fileName;
  link.click();
  URL.revokeObjectURL(url);
}

export const loadUsageReportEffect = createEffect(
  (actions$ = inject(Actions), api = inject(AdminApiService)) =>
    actions$.pipe(
      ofType(adminActions.loadUsageReport),
      switchMap(({ from, to }) =>
        api.getUsageReport(from, to).pipe(
          map((report) => adminActions.loadUsageReportSuccess({ report })),
          catchError((error) =>
            of(adminActions.loadUsageReportFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const loadUsageLimitsEffect = createEffect(
  (actions$ = inject(Actions), api = inject(AdminApiService)) =>
    actions$.pipe(
      ofType(adminActions.loadUsageLimits),
      switchMap(() =>
        api.getUsageLimits().pipe(
          map((limits) => adminActions.loadUsageLimitsSuccess({ limits })),
          catchError((error) =>
            of(adminActions.loadUsageLimitsFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const saveUsageLimitsEffect = createEffect(
  (actions$ = inject(Actions), api = inject(AdminApiService)) =>
    actions$.pipe(
      ofType(adminActions.saveUsageLimits),
      switchMap(({ limits }) =>
        api.saveUsageLimits(limits).pipe(
          map((saved) => adminActions.saveUsageLimitsSuccess({ limits: saved })),
          catchError((error) =>
            of(adminActions.saveUsageLimitsFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const loadArchivedConversationsEffect = createEffect(
  (actions$ = inject(Actions), api = inject(AdminApiService)) =>
    actions$.pipe(
      ofType(adminActions.loadArchivedConversations),
      switchMap(() =>
        api.listArchivedConversations().pipe(
          map((conversations) =>
            adminActions.loadArchivedConversationsSuccess({ conversations })
          ),
          catchError((error) =>
            of(adminActions.loadArchivedConversationsFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const openArchivedConversationEffect = createEffect(
  (actions$ = inject(Actions), api = inject(AdminApiService)) =>
    actions$.pipe(
      ofType(adminActions.openArchivedConversation),
      switchMap(({ conversationId }) =>
        api.getArchivedConversation(conversationId).pipe(
          map((conversation) => adminActions.openArchivedConversationSuccess({ conversation })),
          catchError((error) =>
            of(adminActions.openArchivedConversationFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const deleteArchivedConversationEffect = createEffect(
  (actions$ = inject(Actions), api = inject(AdminApiService)) =>
    actions$.pipe(
      ofType(adminActions.deleteArchivedConversation),
      mergeMap(({ conversationId }) =>
        api.deleteArchivedConversation(conversationId).pipe(
          map(() => adminActions.deleteArchivedConversationSuccess({ conversationId })),
          catchError((error) =>
            of(adminActions.deleteArchivedConversationFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const loadAuditEventsEffect = createEffect(
  (actions$ = inject(Actions), api = inject(AdminApiService)) =>
    actions$.pipe(
      ofType(adminActions.loadAuditEvents),
      switchMap(({ filters }) =>
        api.listAuditEvents(filters).pipe(
          map((events) => adminActions.loadAuditEventsSuccess({ events })),
          catchError((error) =>
            of(adminActions.loadAuditEventsFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const adminEffects = {
  loadCuratorFeedbackEffect,
  reviewFeedbackEffect,
  exportFeedbackEffect,
  loadUsageReportEffect,
  loadUsageLimitsEffect,
  saveUsageLimitsEffect,
  loadArchivedConversationsEffect,
  openArchivedConversationEffect,
  deleteArchivedConversationEffect,
  loadAuditEventsEffect
};
