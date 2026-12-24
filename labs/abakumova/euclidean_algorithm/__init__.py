"""Лабораторная работа: Алгоритм Евклида."""

from .automatos import EuclidContext, EuclidController, EuclidView, ViewContext
from .contracts import (
    CalculationMode,
    ControlsPresentation,
    DataPresentation,
    EuclidSnapshot,
    SnapshotPhase,
    StartInput,
    StatusPresentation,
)
from .program import Sample, build_sample

__all__ = [
    "CalculationMode",
    "ControlsPresentation",
    "DataPresentation",
    "EuclidContext",
    "EuclidController",
    "EuclidSnapshot",
    "EuclidView",
    "Sample",
    "SnapshotPhase",
    "StartInput",
    "StatusPresentation",
    "ViewContext",
    "build_sample",
]
