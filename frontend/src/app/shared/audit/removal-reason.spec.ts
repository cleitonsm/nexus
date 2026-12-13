import { describe, expect, it } from "vitest";

import { removalReason } from "./removal-reason";

describe("removalReason (SPEC-018, CT-152)", () => {
  it("traduz os motivos gravados pelo backend", () => {
    expect(removalReason("conversation_deleted")).toBe("conversa excluída");
    expect(removalReason("expired")).toBe("prazo de retenção");
  });

  it("mostra o codigo desconhecido como veio e ignora ausente", () => {
    expect(removalReason("outro_motivo")).toBe("outro_motivo");
    expect(removalReason(undefined)).toBeNull();
    expect(removalReason("")).toBeNull();
    expect(removalReason(3)).toBeNull();
  });
});
