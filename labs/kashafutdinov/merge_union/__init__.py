"""Лабораторная работа «Слияние: объединение» (C = A ∪ B)."""

from .automatos import UnionContext, UnionController, UnionView, UnionViewContext
from .contracts import (
    CalculationMode,
    ControlsPresentation,
    DataPresentation,
    PaintRange,
    PointerMark,
    SnapshotPhase,
    StartInput,
    StatusPresentation,
    StepAction,
    UnionSnapshot,
)
from .program import UnionProgram, build_program

__all__ = [
    "CalculationMode",
    "ControlsPresentation",
    "DataPresentation",
    "PaintRange",
    "PointerMark",
    "SnapshotPhase",
    "StartInput",
    "StatusPresentation",
    "StepAction",
    "UnionContext",
    "UnionController",
    "UnionProgram",
    "UnionSnapshot",
    "UnionView",
    "UnionViewContext",
    "build_program",
]
