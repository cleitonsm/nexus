import { createActionGroup, emptyProps, props } from "@ngrx/store";

import { HomeAssistants } from "../../shared/models/nexus.models";

/** SPEC-016: acesso rapido da tela inicial (fatia propria desde a SPEC-022). */
export const homeActions = createActionGroup({
  source: "Home",
  events: {
    "Load Home Assistants": emptyProps(),
    "Load Home Assistants Success": props<{ homeAssistants: HomeAssistants }>(),
    "Load Home Assistants Failure": props<{ error: string }>(),
    "Open Home Assistants Dialog": emptyProps(),
    "Close Home Assistants Dialog": emptyProps(),
    "Save Home Assistants": props<{ assistantIds: string[]; defaultAssistantId: string }>(),
    "Save Home Assistants Success": props<{ homeAssistants: HomeAssistants }>(),
    "Save Home Assistants Failure": props<{ error: string }>()
  }
});
