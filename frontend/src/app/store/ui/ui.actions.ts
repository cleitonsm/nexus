import { createActionGroup, emptyProps } from "@ngrx/store";

/** Acoes da fatia ``ui`` (SPEC-022): fechar a mensagem geral das telas. */
export const uiActions = createActionGroup({
  source: "Ui",
  events: {
    "Clear Error": emptyProps()
  }
});
