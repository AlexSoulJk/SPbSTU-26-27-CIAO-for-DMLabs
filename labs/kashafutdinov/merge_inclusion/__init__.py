"""Лабораторная работа «Слияние: включение» (A ⊆ B)."""

from .automatos import (
    InclusionContext,
    InclusionController,
    InclusionView,
    InclusionViewContext,
)
from .contracts import (
    CalculationMode,
    ControlsPresentation,
    DataPresentation,
    InclusionSnapshot,
    PaintRange,
    PointerMark,
    SnapshotPhase,
    StartInput,
    StatusPresentation,
    StepAction,
)
from .program import InclusionProgram, build_program

__all__ = [
    "CalculationMode",
    "ControlsPresentation",
    "DataPresentation",
    "InclusionContext",
    "InclusionController",
    "InclusionProgram",
    "InclusionSnapshot",
    "InclusionView",
    "InclusionViewContext",
    "PaintRange",
    "PointerMark",
    "SnapshotPhase",
    "StartInput",
    "StatusPresentation",
    "StepAction",
    "build_program",
]
