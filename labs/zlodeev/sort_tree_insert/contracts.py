from __future__ import annotations
from dataclasses import dataclass

TreeSnapshot = tuple | None


@dataclass(frozen=True, slots=True)
class StartInput:
    keys: tuple[int, ...]
    a: int


@dataclass(frozen=True, slots=True)
class DataPresentation:
    tree: TreeSnapshot
    highlight: int | None
    message: str


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    show_start: bool
    input_enabled: bool
    show_next: bool
    next_enabled: bool
    show_reset: bool
    show_finish: bool


@dataclass(frozen=True, slots=True)
class StatusPresentation:
    text: str


INITIAL_CONTROLS = ControlsPresentation(True, True, False, False, False, False)
WAITING_CONTROLS = ControlsPresentation(False, False, True, True, True, True)
DONE_CONTROLS = ControlsPresentation(True, True, False, False, True, False)

__all__ = ["TreeSnapshot", "StartInput", "DataPresentation",
           "ControlsPresentation", "StatusPresentation",
           "INITIAL_CONTROLS", "WAITING_CONTROLS", "DONE_CONTROLS"]