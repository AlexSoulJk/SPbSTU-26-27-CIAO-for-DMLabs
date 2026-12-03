"""Лабораторная «Алгоритм Уоршалла» (транзитивное замыкание, п. 1.5.2)."""

from .automatos import Controller, ControllerContext, ViewContext, WarshallView
from .contracts import (
    CalculationMode,
    ControlsPresentation,
    DataPresentation,
    Matrix,
    StartInput,
    StatusPresentation,
    StepKind,
    WarshallSnapshot,
)
from .program import Sample, build_sample
from .parsing import EXAMPLE_RELATION, MAX_N, parse_relation

__all__ = [
    "CalculationMode",
    "Controller",
    "ControllerContext",
    "ControlsPresentation",
    "DataPresentation",
    "EXAMPLE_RELATION",
    "MAX_N",
    "Matrix",
    "Sample",
    "StartInput",
    "StatusPresentation",
    "StepKind",
    "ViewContext",
    "WarshallSnapshot",
    "WarshallView",
    "build_sample",
    "parse_relation",
]
