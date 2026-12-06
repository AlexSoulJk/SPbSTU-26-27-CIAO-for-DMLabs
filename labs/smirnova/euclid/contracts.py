"""DTO лабораторной работы: алгоритм Евклида (поиск НОД)."""



from __future__ import annotations



from dataclasses import dataclass

from enum import Enum





class ExecutionMode(str, Enum):

    """Режим выполнения алгоритма Евклида."""



    STEP_BY_STEP = "step_by_step"

    RUN_TO_COMPLETION = "run_to_completion"





class SnapshotPhase(str, Enum):

    """Фаза доменного снимка, передаваемого из Controller во View."""



    IDLE = "idle"

    RUNNING = "running"

    COMPLETED = "completed"





@dataclass(frozen=True, slots=True)

class StartInput:

    a: int

    b: int

    mode: ExecutionMode





@dataclass(frozen=True, slots=True)

class StepRecord:

    step_index: int

    a_before: int

    b_before: int

    quotient: int

    remainder: int





@dataclass(frozen=True, slots=True)

class EuclidSnapshot:

    initial_a: int

    initial_b: int

    a: int

    b: int

    r: int | None

    last_a: int | None

    last_b: int | None

    last_quotient: int | None

    step_count: int

    tick_count: int

    history: tuple[StepRecord, ...]

    phase: SnapshotPhase





@dataclass(frozen=True, slots=True)

class DataPresentation:

    initial_a: int

    initial_b: int

    a: int

    b: int

    r: int | None

    last_a: int | None

    last_b: int | None

    last_quotient: int | None

    step_count: int

    tick_count: int

    history: tuple[StepRecord, ...]

    completed: bool





@dataclass(frozen=True, slots=True)

class ControlsPresentation:

    show_init: bool

    inputs_enabled: bool

    show_next: bool

    next_enabled: bool

    show_reset: bool

    reset_enabled: bool

    show_finish: bool

    finish_enabled: bool





@dataclass(frozen=True, slots=True)

class StatusPresentation:

    text: str





__all__ = [

    "ControlsPresentation",

    "DataPresentation",

    "EuclidSnapshot",

    "ExecutionMode",

    "SnapshotPhase",

    "StartInput",

    "StatusPresentation",

    "StepRecord",

]
