"""Типизированные DTO для визуализатора Решето Эратосфена."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class StartInput:
    limit: int


@dataclass(frozen=True, slots=True)
class SieveSnapshot:
    limit: int
    current_prime: int | None
    primes: tuple[int, ...]
    candidates: frozenset[int]
    crossed_now: tuple[int, ...]
    finished: bool


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    start_enabled: bool
    next_enabled: bool
