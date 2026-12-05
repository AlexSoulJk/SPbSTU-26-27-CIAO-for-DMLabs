"""Лабораторная работа: алгоритм «Решето Эратосфена»."""

from .automatos import (
    EratosthenesContext,
    EratosthenesController,
    EratosthenesView,
    ViewContext,
)
from .contracts import (
    ControlsPresentation,
    DataPresentation,
    EratosthenesSnapshot,
    ExecutionMode,
    SnapshotPhase,
    StartInput,
    StatusPresentation,
    StepRecord,
)
from .program import EratosthenesProgram, build_program

__all__ = [
    "ControlsPresentation",
    "DataPresentation",
    "EratosthenesContext",
    "EratosthenesController",
    "EratosthenesProgram",
    "EratosthenesSnapshot",
    "EratosthenesView",
    "ExecutionMode",
    "SnapshotPhase",
    "StartInput",
    "StatusPresentation",
    "StepRecord",
    "ViewContext",
    "build_program",
]