"""DTO и проверка входных данных алгоритма построения двоичного кода."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

class CalculationMode(str, Enum):
    """Когда Controller получает следующий tick."""

    STEP_BY_STEP = "step_by_step"
    RUN_TO_COMPLETION = "run_to_completion"

    @property
    def title(self) -> str:
        return "Пошагово" if self is CalculationMode.STEP_BY_STEP else "Автоматически"

    @classmethod
    def from_title(cls, title: str) -> CalculationMode:
        for mode in cls:
            if mode.title == title:
                return mode
        raise ValueError(f"Неизвестный режим запуска: {title!r}")


class AlgorithmPhase(str, Enum):
    """Семантическая фаза снимка Controller."""

    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    """Полное описание доступных действий и полей ввода."""

    input_enabled: bool
    mode_enabled: bool
    show_start: bool
    show_next: bool
    next_enabled: bool
    show_reset: bool
    show_finish: bool


@dataclass(frozen=True, slots=True)
class StatusPresentation:
    text: str


def idle_controls() -> ControlsPresentation:
    return ControlsPresentation(True, True, True, False, False, False, False)


def busy_controls() -> ControlsPresentation:
    return ControlsPresentation(False, False, False, False, False, False, False)


def running_step_controls() -> ControlsPresentation:
    return ControlsPresentation(False, False, False, True, True, False, False)


def busy_step_controls() -> ControlsPresentation:
    return ControlsPresentation(False, False, False, True, False, False, False)


def completed_controls() -> ControlsPresentation:
    return ControlsPresentation(False, False, False, False, False, True, True)


def final_controls() -> ControlsPresentation:
    return ControlsPresentation(False, False, False, False, False, False, False)


class ViewStage(str, Enum):
    """Этап показа, соответствующий состояниям View из CIAO-описания."""

    INITIAL = "initial"
    DIGIT = "digit"
    RESULT = "result"


def binary_from_lsb_bits(bits: tuple[int, ...]) -> str:
    """Собирает запись числа из битов, накопленных от младшего к старшему."""

    if not bits:
        return "0"
    return "".join(str(bit) for bit in reversed(bits))


@dataclass(frozen=True, slots=True)
class StartInput:
    """Вход алгоритма: целое N >= 0 и выбранный режим продвижения."""

    number: int
    mode: CalculationMode = CalculationMode.STEP_BY_STEP

    def __post_init__(self) -> None:
        if type(self.number) is not int:
            raise ValueError("N должно быть целым числом")
        if self.number < 0:
            raise ValueError("N должно быть неотрицательным: N >= 0")
        if not isinstance(self.mode, CalculationMode):
            raise ValueError("Неизвестный режим вычисления")


@dataclass(frozen=True, slots=True)
class BinarySnapshot:
    """Снимок модели Controller, передаваемый View командой draw."""

    original: int
    number: int
    bits: tuple[int, ...]
    index: int
    tick_count: int
    phase: AlgorithmPhase
    mode: CalculationMode


@dataclass(frozen=True, slots=True)
class BinaryDataPresentation:
    """Неизменяемое представление данных для Tkinter и Streamlit."""

    original: int
    number: int
    bits: tuple[int, ...]
    binary: str | None
    stage: ViewStage
    index: int
    tick_count: int
    phase: AlgorithmPhase
    mode: CalculationMode

    @property
    def last_bit(self) -> int | None:
        return self.bits[-1] if self.bits else None

    @property
    def binary_with_base(self) -> str:
        return f"{self.binary}₂" if self.binary is not None else "—"


__all__ = [
    "AlgorithmPhase",
    "BinaryDataPresentation",
    "BinarySnapshot",
    "CalculationMode",
    "ControlsPresentation",
    "StartInput",
    "StatusPresentation",
    "ViewStage",
    "binary_from_lsb_bits",
    "busy_controls",
    "busy_step_controls",
    "completed_controls",
    "final_controls",
    "idle_controls",
    "running_step_controls",
]
