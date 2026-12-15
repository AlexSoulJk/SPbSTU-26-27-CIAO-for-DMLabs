from __future__ import annotations
import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox, ttk
from ciao.visualization import BaseWindow, UIErrorInfo
from ..contracts import (
    ControlsPresentation,
    DataPresentation,
    StartInput,
    StatusPresentation,
    PascalPhase,
)

_PHASE_LABELS = {
    PascalPhase.IDLE: "ожидание",
    PascalPhase.CHECKING: "проверка",
    PascalPhase.INITIALIZING: "инициализация",
    PascalPhase.RUNNING: "вычисление",
    PascalPhase.COMPLETED: "завершено",
}

@dataclass(frozen=True, slots=True)
class _InitialWindowConfig:
    data: DataPresentation
    controls: ControlsPresentation
    status: StatusPresentation

_INITIAL_WINDOW_CONFIG = _InitialWindowConfig(
    data=DataPresentation(phase=PascalPhase.IDLE, m=0, n=0, k=0, i=0, j=0, A=(), u=None, v=None, R=None, message=""),
    controls=ControlsPresentation(True, True, False, False, False, False),
    status=StatusPresentation("Готов к запуску"),
)

class Window(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)
        self._build_input_section()
        self._build_presentation_section()
        self._build_action_section()
        self._apply_initial_config(_INITIAL_WINDOW_CONFIG)

    def _build_input_section(self) -> None:
        input_frame = ttk.Frame(self)
        input_frame.grid(row=0, column=0, sticky="ew")
        input_frame.columnconfigure(1, weight=1)
        input_frame.columnconfigure(3, weight=1)
        ttk.Label(input_frame, text="m:").grid(row=0, column=0, sticky="w")
        self._m = tk.StringVar(master=self, value="5")
        ttk.Entry(input_frame, textvariable=self._m, width=10).grid(row=0, column=1, sticky="w", padx=(4, 12))
        ttk.Label(input_frame, text="n:").grid(row=0, column=2, sticky="w")
        self._n = tk.StringVar(master=self, value="2")
        ttk.Entry(input_frame, textvariable=self._n, width=10).grid(row=0, column=3, sticky="w")

    def _build_presentation_section(self) -> None:
        self._info = ttk.Label(self, anchor="w", font=("TkDefaultFont", 10, "bold"))
        self._info.grid(row=1, column=0, sticky="w", pady=(8, 4))
        self._array = ttk.Label(self, anchor="w", font=("Courier", 12))
        self._array.grid(row=2, column=0, sticky="w", pady=4)
        self._calc = ttk.Label(self, anchor="w", font=("TkDefaultFont", 10))
        self._calc.grid(row=3, column=0, sticky="w", pady=4)
        self._status = ttk.Label(self)
        self._status.grid(row=4, column=0, pady=8)

    def _build_action_section(self) -> None:
        controls = ttk.Frame(self)
        controls.grid(row=5, column=0, pady=(4, 0))
        self.start_button = ttk.Button(controls, text="Начать")
        self.next_button = ttk.Button(controls, text="Следующий шаг")
        self.reset_button = ttk.Button(controls, text="Сброс")
        self.finish_button = ttk.Button(controls, text="Завершить")
        for column, button in enumerate((self.start_button, self.next_button, self.reset_button, self.finish_button)):
            button.grid(row=0, column=column, padx=4)

    def _apply_initial_config(self, config: _InitialWindowConfig) -> None:
        self.render_data(config.data)
        self.render_controls(config.controls)
        self.render_status(config.status)

    def read_start_input(self) -> StartInput:
        try:
            m, n = int(self._m.get().strip()), int(self._n.get().strip())
            if m < 0 or n < 0:
                raise ValueError("m и n должны быть неотрицательными")
            return StartInput(m=m, n=n)
        except ValueError as e:
            raise ValueError(f"Некорректный ввод: {e}")

    def render_data(self, presentation: DataPresentation) -> None:
        self._info.configure(text=f"m={presentation.m}, n={presentation.n}, k={presentation.k} | Фаза: {_PHASE_LABELS.get(presentation.phase, presentation.phase)}")
        self._array.configure(text=f"Массив A: {list(presentation.A)}" if presentation.A else "Массив A: []")
        if presentation.u is not None and presentation.v is not None:
            self._calc.configure(text=f"Вычисление: A[{presentation.j}] = {presentation.u} + {presentation.v} = {presentation.u + presentation.v}")
        elif presentation.R is not None and presentation.phase == PascalPhase.COMPLETED:
            self._calc.configure(text=f"Итоговый результат: C({presentation.m}, {presentation.n}) = {presentation.R}")
        else:
            self._calc.configure(text="")

    def render_controls(self, presentation: ControlsPresentation) -> None:
        self._set_button(self.start_button, presentation.show_start, presentation.input_enabled)
        self._set_button(self.next_button, presentation.show_next, presentation.next_enabled)
        self._set_button(self.reset_button, presentation.show_reset, True)
        self._set_button(self.finish_button, presentation.show_finish, True)
        state = "normal" if presentation.input_enabled else "disabled"
        for child in self.winfo_children():
            if isinstance(child, ttk.Frame):
                for grandchild in child.winfo_children():
                    if isinstance(grandchild, ttk.Entry):
                        grandchild.configure(state=state)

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

__all__ = ["Window"]