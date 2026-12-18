"""Лабораторная работа: Сортировка пузырьком."""

from .automatos import BubbleController, BubbleContext, BubbleView, ViewContext
from .contracts import (
    BubbleSnapshot,
    CalculationMode,
    ControlsPresentation,
    DataPresentation,
    SnapshotPhase,
    StartInput,
    StatusPresentation,
)
from .program import Sample, build_sample

__all__ = [
    "BubbleContext",
    "BubbleController",
    "BubbleSnapshot",
    "BubbleView",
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
