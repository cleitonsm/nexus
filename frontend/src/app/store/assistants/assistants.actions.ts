import { createActionGroup, emptyProps, props } from "@ngrx/store";

import {
  Assistant,
  AssistantProfileInput
} from "../../shared/models/nexus.models";

/** Assistentes: lista, criação, edição, exclusão e grupos de acesso (fatia propria desde a SPEC-022). */
export const assistantsActions = createActionGroup({
  source: "Assistants",
  events: {
    "Load Assistants": emptyProps(),
    "Load Assistants Success": props<{ assistants: Assistant[] }>(),
    "Load Assistants Failure": props<{ error: string }>(),
    "Create Assistant": props<{
      name: string;
      description: string | null;
      initialPrompt: string | null;
      documentFiles: File[];
      documentMetadata: Record<string, string>;
    }>(),
    "Create Assistant Success": props<{ assistant: Assistant }>(),
    "Create Assistant Failure": props<{ error: string }>(),
    "Open Create Assistant Modal": emptyProps(),
    "Close Create Assistant Modal": emptyProps(),
    "Update Assistant": props<{ assistantId: string; input: AssistantProfileInput }>(),
    "Update Assistant Success": props<{ assistant: Assistant }>(),
    "Update Assistant Failure": props<{ error: string }>(),
    "Delete Assistant": props<{ assistantId: string }>(),
    /** ``fallbackAssistantId``: o primeiro dos que sobram, que assume se o excluido estava ativo. */
    "Delete Assistant Success": props<{ assistantId: string; fallbackAssistantId: string | null }>(),
    "Delete Assistant Failure": props<{ error: string }>(),
    "Set Assistant Groups": props<{ assistantId: string; groups: string[] }>(),
    "Set Assistant Groups Success": props<{ assistantId: string; groups: string[] }>(),
    "Set Assistant Groups Failure": props<{ error: string }>(),
    "Load Available Groups": emptyProps(),
    "Load Available Groups Success": props<{ groups: string[] }>(),
    "Load Available Groups Failure": emptyProps()
  }
});
