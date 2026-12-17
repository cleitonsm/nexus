import { inject } from "@angular/core";
import { Actions, createEffect, ofType } from "@ngrx/effects";
import { Store } from "@ngrx/store";
import { catchError, exhaustMap, map, mergeMap, of, switchMap, withLatestFrom } from "rxjs";

import { AssistantsApiService } from "../../core/services/assistants-api.service";
import { describeProfileError } from "../../shared/assistants/assistant-profile";
import { describeApiError } from "../../shared/documents/document-lifecycle";
import { documentsActions } from "../documents/documents.actions";
import { assistantsActions } from "./assistants.actions";
import { selectAssistants } from "./assistants.selectors";

function resolveError(error: unknown): string {
  return describeApiError(error);
}

export const loadAssistantsEffect = createEffect(
  (actions$ = inject(Actions), api = inject(AssistantsApiService)) =>
    actions$.pipe(
      ofType(assistantsActions.loadAssistants),
      switchMap(() =>
        api.listAssistants().pipe(
          map((assistants) => assistantsActions.loadAssistantsSuccess({ assistants })),
          catchError((error) =>
            of(assistantsActions.loadAssistantsFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const createAssistantEffect = createEffect(
  (actions$ = inject(Actions), api = inject(AssistantsApiService)) =>
    actions$.pipe(
      ofType(assistantsActions.createAssistant),
      switchMap(({ name, description, initialPrompt, documentFiles, documentMetadata }) =>
        api.createAssistant({ name, description, initial_prompt: initialPrompt }).pipe(
          mergeMap((assistant) =>
            of(
              assistantsActions.createAssistantSuccess({ assistant }),
              ...documentFiles.map((file) =>
                documentsActions.uploadDocument({
                  assistantId: assistant.id,
                  file,
                  metadata: documentMetadata
                })
              )
            )
          ),
          catchError((error) =>
            // SPEC-017: mesmos codigos da edicao (RN-51), em portugues.
            of(assistantsActions.createAssistantFailure({ error: describeProfileError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const updateAssistantEffect = createEffect(
  (actions$ = inject(Actions), api = inject(AssistantsApiService)) =>
    actions$.pipe(
      ofType(assistantsActions.updateAssistant),
      exhaustMap(({ assistantId, input }) =>
        api.updateAssistant(assistantId, input).pipe(
          map((assistant) => assistantsActions.updateAssistantSuccess({ assistant })),
          catchError((error) =>
            of(assistantsActions.updateAssistantFailure({ error: describeProfileError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const deleteAssistantEffect = createEffect(
  (actions$ = inject(Actions), api = inject(AssistantsApiService), store = inject(Store)) =>
    actions$.pipe(
      ofType(assistantsActions.deleteAssistant),
      switchMap(({ assistantId }) =>
        api.deleteAssistant(assistantId).pipe(
          // A lista e lida na resposta, como o reducer fazia antes da SPEC-022.
          withLatestFrom(store.select(selectAssistants)),
          map(([, assistants]) =>
            assistantsActions.deleteAssistantSuccess({
              assistantId,
              fallbackAssistantId: assistants.find((item) => item.id !== assistantId)?.id ?? null
            })
          ),
          catchError((error) =>
            of(assistantsActions.deleteAssistantFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const setAssistantGroupsEffect = createEffect(
  (actions$ = inject(Actions), api = inject(AssistantsApiService)) =>
    actions$.pipe(
      ofType(assistantsActions.setAssistantGroups),
      switchMap(({ assistantId, groups }) =>
        api.setAssistantGroups(assistantId, groups).pipe(
          map((result) =>
            assistantsActions.setAssistantGroupsSuccess({ assistantId, groups: result.groups })
          ),
          catchError((error) =>
            of(assistantsActions.setAssistantGroupsFailure({ error: resolveError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

/** Depois de enviar, substituir ou reprocessar, a lista e lida de novo. */
/**
 * RNF-33, D4: enquanto houver documento pendente ou processando, a lista e
 * consultada de novo a cada 3 s. Para quando tudo terminou, quando outro
 * assistente e selecionado ou quando a tela de documentos e fechada.
 */
/** Acompanha a reindexacao sem recarregar a pagina; para ao sair da tela. */
export const loadAvailableGroupsEffect = createEffect(
  (actions$ = inject(Actions), api = inject(AssistantsApiService)) =>
    actions$.pipe(
      ofType(assistantsActions.loadAvailableGroups),
      switchMap(() =>
        api.listGroups().pipe(
          map((groups) => assistantsActions.loadAvailableGroupsSuccess({ groups })),
          catchError(() => of(assistantsActions.loadAvailableGroupsFailure()))
        )
      )
    ),
  { functional: true }
);

export const assistantsEffects = {
  loadAssistantsEffect,
  createAssistantEffect,
  updateAssistantEffect,
  deleteAssistantEffect,
  setAssistantGroupsEffect,
  loadAvailableGroupsEffect
};
