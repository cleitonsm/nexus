import { inject } from "@angular/core";
import { Actions, createEffect, ofType } from "@ngrx/effects";
import { Store } from "@ngrx/store";
import { catchError, filter, map, of, switchMap, withLatestFrom } from "rxjs";

import { HomeApiService } from "../../core/services/home-api.service";
import { describeApiError } from "../../shared/documents/document-lifecycle";
import { conversationsActions } from "../conversations/conversations.actions";
import { selectActiveAssistantId, selectCurrentConversationId } from "../conversations/conversations.selectors";
import { homeActions } from "./home.actions";
import { selectHomeCards } from "./home.selectors";
import { assistantsActions } from "../assistants/assistants.actions";

/**
 * SPEC-016: o acesso rapido depende da lista de assistentes visiveis, entao e
 * recarregado sempre que ela muda (carga, criacao e exclusao).
 */
export const loadHomeAssistantsTriggerEffect = createEffect(
  (actions$ = inject(Actions)) =>
    actions$.pipe(
      ofType(
        assistantsActions.loadAssistantsSuccess,
        assistantsActions.createAssistantSuccess,
        assistantsActions.deleteAssistantSuccess
      ),
      map(() => homeActions.loadHomeAssistants())
    ),
  { functional: true }
);

export const loadHomeAssistantsEffect = createEffect(
  (actions$ = inject(Actions), api = inject(HomeApiService)) =>
    actions$.pipe(
      ofType(homeActions.loadHomeAssistants),
      switchMap(() =>
        api.getHomeAssistants().pipe(
          map((homeAssistants) => homeActions.loadHomeAssistantsSuccess({ homeAssistants })),
          catchError((error) =>
            of(homeActions.loadHomeAssistantsFailure({ error: describeApiError(error) }))
          )
        )
      )
    ),
  { functional: true }
);

export const saveHomeAssistantsEffect = createEffect(
  (actions$ = inject(Actions), api = inject(HomeApiService)) =>
    actions$.pipe(
      ofType(homeActions.saveHomeAssistants),
      switchMap(({ assistantIds, defaultAssistantId }) =>
        api
          .saveHomeAssistants({
            assistant_ids: assistantIds,
            default_assistant_id: defaultAssistantId
          })
          .pipe(
            map((homeAssistants) => homeActions.saveHomeAssistantsSuccess({ homeAssistants })),
            catchError((error) =>
              of(homeActions.saveHomeAssistantsFailure({ error: describeApiError(error) }))
            )
          )
      )
    ),
  { functional: true }
);

/**
 * SPEC-016 (D5, RF-105): sem conversa aberta, o padrao e o assistente ativo.
 * Vale ao carregar (sem assistente ativo) e ao salvar o acesso rapido na tela
 * inicial. Uma conversa aberta nunca e trocada.
 */
export const applyDefaultAssistantEffect = createEffect(
  (actions$ = inject(Actions), store = inject(Store)) =>
    actions$.pipe(
      ofType(
        homeActions.loadHomeAssistantsSuccess,
        // Sem a resposta, os cartoes seguem a D4 sobre a lista local.
        homeActions.loadHomeAssistantsFailure,
        homeActions.saveHomeAssistantsSuccess
      ),
      withLatestFrom(
        store.select(selectHomeCards),
        store.select(selectActiveAssistantId),
        store.select(selectCurrentConversationId)
      ),
      filter(([action, cards, activeId, conversationId]) => {
        if (!cards.defaultId || conversationId !== null || cards.defaultId === activeId) {
          return false;
        }
        return action.type === homeActions.saveHomeAssistantsSuccess.type || activeId === null;
      }),
      map(([, cards]) => conversationsActions.applyDefaultAssistant({ assistantId: cards.defaultId! }))
    ),
  { functional: true }
);

export const homeEffects = {
  loadHomeAssistantsTriggerEffect,
  loadHomeAssistantsEffect,
  saveHomeAssistantsEffect,
  applyDefaultAssistantEffect
};
