"""Визуализатор алгоритма Евклида."""

from .contracts import (
    CalculationMode,
    SnapshotPhase,
    StartInput,
    EuclideanSnapshot,
    DataPresentation,
    ControlsPresentation,
    StatusPresentation,
)

from .program import Sample, build_sample

__all__ = [
    "CalculationMode",
    "SnapshotPhase",
    "StartInput",
    "EuclideanSnapshot",
    "DataPresentation",
    "ControlsPresentation",
    "StatusPresentation",
    "Sample",
    "build_sample",
]