import "@angular/compiler";
import { describe, expect, it } from "vitest";

import { homeActions } from "../home/home.actions";
import { conversationsActions } from "../conversations/conversations.actions";
import { initialUiState, uiReducer } from "./ui.reducer";
import { adminActions } from "../admin/admin.actions";
import { documentsActions } from "../documents/documents.actions";
import { assistantsActions } from "../assistants/assistants.actions";
import { uiActions } from "./ui.actions";

const shown = { error: "Erro anterior.", notice: "Aviso anterior." };

describe("mensagens gerais (SPEC-022, fatia ui)", () => {
  it("clearError apaga o erro e o aviso", () => {
    expect(uiReducer(shown, uiActions.clearError())).toEqual(initialUiState);
  });

  it("o início de uma ação apaga o erro de qualquer tela e mantém o aviso", () => {
    const starts = [
      assistantsActions.loadAssistants(),
      conversationsActions.deleteConversation({ assistantId: "a1", conversationId: "c1" }),
      adminActions.loadAuditEvents({ filters: { userId: "", action: "", assistantId: "", from: "", to: "" } }),
      documentsActions.startReindex({ assistantId: "a1" })
    ];
    for (const action of starts) {
      expect(uiReducer(shown, action)).toEqual({ error: null, notice: "Aviso anterior." });
    }
  });

  it("revisar avaliação e gravar limites apagam também o aviso", () => {
    expect(
      uiReducer(shown, adminActions.saveUsageLimits({ limits: { per_minute: 1, per_day: 2 } }))
    ).toEqual(initialUiState);
  });

  it("a consulta periódica de documentos não apaga o erro exibido", () => {
    expect(uiReducer(shown, documentsActions.loadDocumentAccess({ assistantId: "a1", background: true }))).toBe(shown);
    expect(uiReducer(shown, documentsActions.loadDocumentAccess({ assistantId: "a1" })).error).toBeNull();
  });

  it("as falhas gerais mostram o erro; as locais não mexem nele", () => {
    expect(uiReducer(initialUiState, conversationsActions.loadConversationFailure({ error: "sumiu" })).error).toBe("sumiu");
    expect(uiReducer(initialUiState, documentsActions.loadIndexStatusFailure({ error: "índice" })).error).toBe("índice");
    expect(uiReducer(initialUiState, homeActions.saveHomeAssistantsFailure({ error: "local" }))).toBe(initialUiState);
    expect(uiReducer(initialUiState, conversationsActions.inferAssistantAndSendFailure({ error: "local" }))).toBe(
      initialUiState
    );
    expect(uiReducer(shown, adminActions.loadUsageLimits())).toBe(shown);
  });

  it("os sucessos administrativos mostram o aviso", () => {
    const limits = uiReducer(
      initialUiState,
      adminActions.saveUsageLimitsSuccess({ limits: { per_minute: 1, per_day: 2, source: "configurado" } })
    );
    expect(limits.notice).toBe("Limites gravados; valem a partir da próxima pergunta.");
  });
});
