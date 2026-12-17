"""SPEC-016: acesso rapido a assistentes na tela inicial.

Regras puras: a selecao gravada pelo usuario (RN-47) e o acesso rapido efetivo,
calculado contra os assistentes que ele pode usar agora (RN-49, D4, D8).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

from .errors import DomainValidationError
from .value_objects import AssistantId

# D1: limite escolhido pelo autor em 2026-10-28. Fica no dominio para mudar
# sem migracao.
MAX_HOME_ASSISTANTS: Final = 4

HOME_ASSISTANTS_EMPTY: Final = "home_assistants_empty"
HOME_ASSISTANTS_LIMIT: Final = "home_assistants_limit"
HOME_ASSISTANTS_DUPLICATE: Final = "home_assistants_duplicate"
HOME_ASSISTANTS_DEFAULT_NOT_SELECTED: Final = "home_assistants_default_not_selected"
# SPEC-018 (RN-57): o resumidor e fixo e ocupa uma das vagas (decisao do autor
# em 2026-10-30, revendo a D1); ele nao entra na lista escolhida.
HOME_ASSISTANT_PINNED: Final = "home_assistant_pinned"


def slot_limit(pinned_id: AssistantId | None) -> int:
    """Vagas escolhidas pelo usuario: com o resumidor fixo, uma a menos."""
    return MAX_HOME_ASSISTANTS - 1 if pinned_id is not None else MAX_HOME_ASSISTANTS
ASSISTANT_NOT_AVAILABLE: Final = "assistant_not_available"


class HomeAssistantsValidationError(DomainValidationError):
    """RN-47/RN-48: selecao invalida; ``code`` vira o ``code`` do 422."""

    def __init__(self, message: str, *, code: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True, slots=True)
class HomeAssistantSelection:
    """Selecao gravada: ids na ordem de marcacao (D7) e o padrao (RN-47).

    SPEC-018 (RN-57): com ``pinned_id``, o assistente fixo ocupa uma das vagas
    sem estar em ``assistant_ids`` e pode ser o padrao.
    """

    assistant_ids: tuple[AssistantId, ...]
    default_id: AssistantId
    pinned_id: AssistantId | None = None

    def __post_init__(self) -> None:
        ids = tuple(self.assistant_ids)
        object.__setattr__(self, "assistant_ids", ids)
        if not ids:
            raise HomeAssistantsValidationError(
                "select at least one assistant.", code=HOME_ASSISTANTS_EMPTY
            )
        limit = slot_limit(self.pinned_id)
        if len(ids) > limit:
            raise HomeAssistantsValidationError(
                f"select at most {limit} assistants.",
                code=HOME_ASSISTANTS_LIMIT,
            )
        if len(set(ids)) != len(ids):
            raise HomeAssistantsValidationError(
                "assistants must not repeat.", code=HOME_ASSISTANTS_DUPLICATE
            )
        if self.pinned_id is not None and self.pinned_id in ids:
            raise HomeAssistantsValidationError(
                "the pinned assistant does not take a slot.", code=HOME_ASSISTANT_PINNED
            )
        if self.default_id not in ids and self.default_id != self.pinned_id:
            raise HomeAssistantsValidationError(
                "the default assistant must be one of the selected.",
                code=HOME_ASSISTANTS_DEFAULT_NOT_SELECTED,
            )

    @property
    def display_order(self) -> tuple[AssistantId, ...]:
        """D7: padrao primeiro, os outros na ordem de marcacao (so as vagas)."""
        if self.default_id not in self.assistant_ids:
            return self.assistant_ids
        return (self.default_id,) + tuple(
            item for item in self.assistant_ids if item != self.default_id
        )

    @property
    def default_is_pinned(self) -> bool:
        return self.pinned_id is not None and self.default_id == self.pinned_id


@dataclass(frozen=True, slots=True)
class EffectiveHomeAssistants:
    """O que a tela inicial mostra agora (RN-49).

    SPEC-018 (RN-57): ``pinned_id`` vem primeiro em ``assistant_ids``.
    """

    assistant_ids: tuple[AssistantId, ...]
    default_id: AssistantId
    customized: bool
    pinned_id: AssistantId | None = None


def effective_home_assistants(
    saved: HomeAssistantSelection | None,
    visible: Sequence[AssistantId],
    *,
    pinned_id: AssistantId | None = None,
) -> EffectiveHomeAssistants | None:
    """RN-49, D4 e D8. ``None`` so quando o usuario nao ve nenhum assistente.

    Com ``pinned_id`` (SPEC-018, RN-57), o resumidor fica fixo no topo, fora
    das vagas; e o padrao de quem nao personalizou e o recuo de quem perdeu o
    padrao gravado. O resultado nunca e ``None``.
    """
    if pinned_id is not None:
        return _with_pinned(saved, visible, pinned_id)
    if not visible:
        return None
    customized = _saved_selection(saved, set(visible))
    if customized is not None:
        return customized
    first = tuple(dict.fromkeys(visible))[:MAX_HOME_ASSISTANTS]
    return EffectiveHomeAssistants(
        assistant_ids=first, default_id=first[0], customized=False
    )


def _saved_selection(
    saved: HomeAssistantSelection | None, visible_set: set[AssistantId]
) -> EffectiveHomeAssistants | None:
    """A seleção gravada, sem os que o usuário deixou de ver; ``None`` se nada sobrou."""
    if saved is None:
        return None
    kept = tuple(item for item in saved.assistant_ids if item in visible_set)
    if not kept:
        return None
    if saved.default_id in kept:
        default_id = saved.default_id
        ordered = tuple(item for item in saved.display_order if item in visible_set)
    else:
        # D8: o padrao sumiu; o primeiro que sobrou assume.
        default_id, ordered = kept[0], kept
    return EffectiveHomeAssistants(assistant_ids=ordered, default_id=default_id, customized=True)


def _with_pinned(
    saved: HomeAssistantSelection | None,
    visible: Sequence[AssistantId],
    pinned_id: AssistantId,
) -> EffectiveHomeAssistants:
    slots = tuple(item for item in dict.fromkeys(visible) if item != pinned_id)
    customized = _saved_with_pinned(saved, slots, pinned_id)
    if customized is not None:
        return customized
    first = slots[: slot_limit(pinned_id)]
    return EffectiveHomeAssistants(
        assistant_ids=(pinned_id,) + first,
        default_id=pinned_id,
        customized=False,
        pinned_id=pinned_id,
    )


def _saved_with_pinned(
    saved: HomeAssistantSelection | None,
    slots: tuple[AssistantId, ...],
    pinned_id: AssistantId,
) -> EffectiveHomeAssistants | None:
    if saved is None:
        return None
    slot_set = set(slots)
    kept = tuple(item for item in saved.assistant_ids if item in slot_set)
    if not kept and saved.default_id != pinned_id:
        return None
    ordered = tuple(item for item in saved.display_order if item in slot_set)[: slot_limit(pinned_id)]
    if saved.default_id in ordered or saved.default_id == pinned_id:
        default_id = saved.default_id
    else:
        default_id = pinned_id  # RN-57: recuo para o resumidor
    return EffectiveHomeAssistants(
        assistant_ids=(pinned_id,) + ordered,
        default_id=default_id,
        customized=True,
        pinned_id=pinned_id,
    )
