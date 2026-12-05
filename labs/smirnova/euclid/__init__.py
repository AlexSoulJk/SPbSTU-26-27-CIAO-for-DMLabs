"""Лабораторная работа: алгоритм Евклида (поиск НОД)."""

from .automatos import (
    EuclidContext,
    EuclidController,
    EuclidView,
    ViewContext,
)
from .contracts import (
    ControlsPresentation,
    DataPresentation,
    EuclidSnapshot,
    ExecutionMode,
    SnapshotPhase,
    StartInput,
    StatusPresentation,
    StepRecord,
)
from .program import EuclidProgram, build_program

__all__ = [
    "ControlsPresentation",
    "DataPresentation",
    "EuclidContext",
    "EuclidController",
    "EuclidProgram",
    "EuclidSnapshot",
    "EuclidView",
    "ExecutionMode",
    "SnapshotPhase",
    "StartInput",
    "StatusPresentation",
    "StepRecord",
    "ViewContext",
    "build_program",
]