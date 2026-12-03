"""Лабораторная «Слияние: объединение» (C = A ∪ B упорядоченных списков)."""

from .automatos import Controller, ControllerContext, MergeView, ViewContext
from .contracts import (
    CalculationMode,
    ControlsPresentation,
    DataPresentation,
    List,
    MergeSnapshot,
    StartInput,
    StatusPresentation,
    StepKind,
)
from .program import Sample, build_sample
from .parsing import EXAMPLE_A, EXAMPLE_B, MAX_LEN, parse_list

__all__ = [
    "CalculationMode",
    "Controller",
    "ControllerContext",
    "ControlsPresentation",
    "DataPresentation",
    "List",
    "EXAMPLE_A",
    "EXAMPLE_B",
    "MAX_LEN",
    "MergeSnapshot",
    "MergeView",
    "Sample",
    "StartInput",
    "StatusPresentation",
    "StepKind",
    "ViewContext",
    "build_sample",
    "parse_list",
]
