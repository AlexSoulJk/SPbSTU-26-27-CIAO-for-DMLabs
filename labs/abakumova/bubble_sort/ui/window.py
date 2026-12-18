"""Tkinter Window для сортировки пузырьком."""

from __future__ import annotations

import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import (
    CalculationMode,
    ControlsPresentation,
    DataPresentation,
    StartInput,
    StatusPresentation,
)

INITIAL_VALUES = (5, 1, 4, 2, 8)


@dataclass(frozen=True, slots=True)
class _InitialWindowConfig:
    data: DataPresentation
    controls: ControlsPresentation
    status: StatusPresentation


_INITIAL_WINDOW_CONFIG = _InitialWindowConfig(
    data=DataPresentation(INITIAL_VALUES, None, len(INITIAL_VALUES), False, 0, 0),
    controls=ControlsPresentation(True, True, False, False, False, False),
    status=StatusPresentation("Введите массив чисел и выберите режим"),
)


class _BubbleDataControl(ttk.Frame):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self._array = ttk.Label(self, font=("Consolas", 12, "bold"))
        self._array.grid(row=0, column=0, pady=(0, 6))
        self._legend = ttk.Label(
            self,
            text="[a, b] — сравниваемая пара | (x) — зафиксированный элемент",
            foreground="#555555",
        )
        self._legend.grid(row=1, column=0, pady=(0, 4))
        self._details = ttk.Label(self)
        self._details.grid(row=2, column=0)

    def render(self, presentation: DataPresentation) -> None:
        pair = set(presentation.compare_pair) if presentation.compare_pair else set()
        rendered: list[str] = []
        for idx, value in enumerate(presentation.values):
            if idx in pair:
                rendered.append(f"[{value}]")
            elif idx >= presentation.sorted_from:
                rendered.append(f"({value})")
            else:
                rendered.append(str(value))

        self._array.configure(text="  ".join(rendered) if rendered else "[]")
        self._details.configure(
            text=(
                f"Сравнений (шагов): {presentation.tick_count} | "
                f"Обменов: {presentation.swaps_count}"
            )
        )


class BubbleSortWindow(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)

        self._build_input_section(_INITIAL_WINDOW_CONFIG.data.values)
        self._build_presentation_section()
        self._build_action_section()
        self._apply_initial_config(_INITIAL_WINDOW_CONFIG)

    def _build_input_section(self, values: tuple[int, ...]) -> None:
        input_frame = ttk.Frame(self)
        input_frame.grid(row=0, column=0, sticky="ew")
        input_frame.columnconfigure(1, weight=1)

        ttk.Label(input_frame, text="Массив:").grid(row=0, column=0, sticky="w")
        self._values = tk.StringVar(
            master=self,
            value=", ".join(map(str, values)),
        )
        self.values_entry = ttk.Entry(input_frame, textvariable=self._values)
        self.values_entry.grid(row=0, column=1, padx=8, sticky="ew")

        ttk.Label(input_frame, text="Режим:").grid(row=1, column=0, sticky="w")
        self._mode = tk.StringVar(
            master=self,
            value=CalculationMode.STEP_BY_STEP.value,
        )
        self.mode_box = ttk.Combobox(
            input_frame,
            state="readonly",
            textvariable=self._mode,
            values=tuple(mode.value for mode in CalculationMode),
        )
        self.mode_box.grid(row=1, column=1, padx=8, pady=(6, 0), sticky="ew")

    def _build_presentation_section(self) -> None:
        self._data_control = _BubbleDataControl(self)
        self._data_control.grid(row=1, column=0, pady=(16, 0))
        self._status = ttk.Label(self)
        self._status.grid(row=2, column=0, pady=8)

    def _build_action_section(self) -> None:
        controls = ttk.Frame(self)
        controls.grid(row=3, column=0, pady=(4, 0))
        self.init_button = ttk.Button(controls, text="Начать")
        self.next_button = ttk.Button(controls, text="Следующий шаг")
        self.reset_button = ttk.Button(controls, text="Сброс")
        self.finish_button = ttk.Button(controls, text="Завершить")
        for column, button in enumerate(
            (
                self.init_button,
                self.next_button,
                self.reset_button,
                self.finish_button,
            )
        ):
            button.grid(row=0, column=column, padx=4)

    def _apply_initial_config(self, config: _InitialWindowConfig) -> None:
        self.render_data(config.data)
        self.render_controls(config.controls)
        self.render_status(config.status)

    def read_start_input(self) -> StartInput:
        tokens = self._values.get().replace(",", " ").split()
        return StartInput(
            values=tuple(int(token) for token in tokens),
            mode=CalculationMode(self._mode.get()),
        )

    def render_data(self, presentation: DataPresentation) -> None:
        self._data_control.render(presentation)

    def render_controls(self, presentation: ControlsPresentation) -> None:
        self._set_button(self.init_button, presentation.show_init, True)
        self._set_button(
            self.next_button,
            presentation.show_next,
            presentation.next_enabled,
        )
        self._set_button(self.reset_button, presentation.show_reset, True)
        self._set_button(self.finish_button, presentation.show_finish, True)
        self.values_entry.configure(
            state="normal" if presentation.mode_enabled else "disabled"
        )
        self.mode_box.configure(
            state="readonly" if presentation.mode_enabled else "disabled"
        )

    def render_status(self, presentation: StatusPresentation) -> None:
        self._status.configure(text=presentation.text)

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message, parent=self)

    @staticmethod
    def _set_button(button: ttk.Button, visible: bool, enabled: bool) -> None:
        if visible:
            button.grid()
        else:
            button.grid_remove()
        button.state(["!disabled"] if enabled else ["disabled"])


__all__ = ["BubbleSortWindow"]
