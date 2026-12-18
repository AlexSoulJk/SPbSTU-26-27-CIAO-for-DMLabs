"""Лабораторная работа: Построение двоичного кода числа."""

from .automatos import BinaryContext, BinaryController, BinaryView, ViewContext
from .contracts import (
    BinarySnapshot,
    CalculationMode,
    ControlsPresentation,
    DataPresentation,
    SnapshotPhase,
    StartInput,
    StatusPresentation,
)
from .program import Sample, build_sample

__all__ = [
    "BinaryContext",
    "BinaryController",
    "BinarySnapshot",
    "BinaryView",
    "CalculationMode",
    "ControlsPresentation",
    "DataPresentation",
    "Sample",
    "SnapshotPhase",
    "StartInput",
    "StatusPresentation",
    "ViewContext",
    "build_sample",
]
