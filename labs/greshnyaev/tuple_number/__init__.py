"""Вычисление номера булева кортежа по схеме Горнера (CIAO)."""

from .contracts import (
    StartInput,
    TupleDataPresentation,
    TupleSnapshot,
    parse_bits,
)
from .program import Sample, build_sample

__all__ = [
    "Sample",
    "StartInput",
    "TupleDataPresentation",
    "TupleSnapshot",
    "build_sample",
    "parse_bits",
]

