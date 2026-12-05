from __future__ import annotations

import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from .contracts import (
    MAX_SIZE,
    CalculationMode,
    ControlsPresentation,
    DataPresentation,
    StartInput,
    StatusPresentation,
)

INITIAL_ROWS = ((1, 0, 1), (1, 1, 1), (0, 0, 0))
INITIAL_X = (1, 0, 1)

COLUMNS = (
    ("step", "Шаг", 50),
    ("i", "i", 40),
    ("j", "j", 40),
    ("f", "f[i, j]", 80),
    ("x", "x[j]", 80),
    ("result", "Результат", 200),
)

_ALLOWED_VALUES = frozenset({0, 1})


@dataclass(frozen=True, slots=True)
class _InitialWindowConfig:

    data: DataPresentation
    controls: ControlsPresentation
    status: StatusPresentation


_INITIAL_WINDOW_CONFIG = _InitialWindowConfig(
    data=DataPresentation(INITIAL_ROWS, INITIAL_X, (), None),
    controls=ControlsPresentation(True, True, False, False, False, False),
    status=StatusPresentation("Введите матрицу f, вектор x и выберите режим"),
)


def _format_rows(rows: tuple[tuple[int, ...], ...]) -> str:
    return "; ".join(", ".join(map(str, row)) for row in rows)


class _SearchDataControl(ttk.Frame):

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        self._matrix = ttk.Label(self, font="TkFixedFont", justify="left")
        self._matrix.grid(row=0, column=0, pady=(0, 4))
        self._details = ttk.Label(self)
        self._details.grid(row=1, column=0, pady=(0, 4))

        table = ttk.Frame(self)
        table.grid(row=2, column=0, sticky="nsew")
        table.columnconfigure(0, weight=1)
        table.rowconfigure(0, weight=1)
        self._tree = ttk.Treeview(
            table,
            columns=[column[0] for column in COLUMNS],
            show="headings",
            height=10,
        )
        for key, title, width in COLUMNS:
            self._tree.heading(key, text=title)
            self._tree.column(key, width=width, anchor="center")
        scroll = ttk.Scrollbar(table, orient="vertical", command=self._tree.yview)
        self._tree.configure(yscrollcommand=scroll.set)
        self._tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

    def render(self, presentation: DataPresentation) -> None:

        last = presentation.steps[-1] if presentation.steps else None
        values = [v for row in presentation.rows for v in row] + list(presentation.x)
        width = max((len(str(v)) for v in values), default=1)

        def cell(value: int, highlighted: bool) -> str:
            text = f"{value:>{width}}"
            return f"[{text}]" if highlighted else f" {text} "

        lines = [
            f"f[{r}]: "
            + " ".join(
                cell(v, last is not None and last.row == r and last.col == c)
                for c, v in enumerate(row, start=1)
            )
            for r, row in enumerate(presentation.rows, start=1)
        ]
        lines.append(
            "x   : "
            + " ".join(
                cell(v, last is not None and last.col == c)
                for c, v in enumerate(presentation.x, start=1)
            )
        )
        self._matrix.configure(text="\n".join(lines))

        result = "—" if presentation.result is None else str(presentation.result)
        self._details.configure(
            text=(
                f"k: {len(presentation.rows)}; n: {len(presentation.x)}; "
                f"сравнений: {len(presentation.steps)}; результат: {result}"
            )
        )

        self._tree.delete(*self._tree.get_children())
        for number, step in enumerate(presentation.steps, start=1):
            outcome = "равно" if step.equal else "≠ → next for i"
            self._tree.insert(
                "",
                "end",
                values=(
                    number,
                    step.row,
                    step.col,
                    step.f_value,
                    step.x_value,
                    outcome,
                ),
            )
        children = self._tree.get_children()
        if children:
            self._tree.see(children[-1])


class BfCalcWindow(ttk.Frame, BaseWindow):

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self._build_input_section(INITIAL_ROWS, INITIAL_X)
        self._build_presentation_section()
        self._build_action_section()
        self._apply_initial_config(_INITIAL_WINDOW_CONFIG)

    def _build_input_section(
        self,
        rows: tuple[tuple[int, ...], ...],
        x: tuple[int, ...],
    ) -> None:

        input_frame = ttk.Frame(self)
        input_frame.grid(row=0, column=0, sticky="ew")
        input_frame.columnconfigure(1, weight=1)

        ttk.Label(input_frame, text="Матрица f:").grid(row=0, column=0, sticky="w")
        self._rows = tk.StringVar(master=self, value=_format_rows(rows))
        self.rows_entry = ttk.Entry(input_frame, textvariable=self._rows)
        self.rows_entry.grid(row=0, column=1, padx=8, sticky="ew")

        ttk.Label(input_frame, text="Вектор x:").grid(row=1, column=0, sticky="w")
        self._x = tk.StringVar(master=self, value=", ".join(map(str, x)))
        self.x_entry = ttk.Entry(input_frame, textvariable=self._x)
        self.x_entry.grid(row=1, column=1, padx=8, pady=(6, 0), sticky="ew")

        ttk.Label(input_frame, text="Режим:").grid(row=2, column=0, sticky="w")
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
        self.mode_box.grid(row=2, column=1, padx=8, pady=(6, 0), sticky="ew")

    def _build_presentation_section(self) -> None:

        self._data_control = _SearchDataControl(self)
        self._data_control.grid(row=1, column=0, pady=(16, 0), sticky="nsew")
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

        rows = tuple(
            tuple(int(token) for token in chunk.replace(",", " ").split())
            for chunk in self._rows.get().split(";")
            if chunk.strip()
        )
        x = tuple(int(token) for token in self._x.get().replace(",", " ").split())

        if not 1 <= len(rows) <= MAX_SIZE:
            raise ValueError(f"Число строк должно быть от 1 до {MAX_SIZE}")
        if not 1 <= len(x) <= MAX_SIZE:
            raise ValueError(f"Длина x должна быть от 1 до {MAX_SIZE}")
        for number, row in enumerate(rows, start=1):
            if len(row) != len(x):
                raise ValueError(
                    f"Строка {number} содержит {len(row)} элементов, а в x их {len(x)}"
                )

        problems: list[str] = []
        for number, row in enumerate(rows, start=1):
            for column, value in enumerate(row, start=1):
                if value not in _ALLOWED_VALUES:
                    problems.append(f"f[{number}, {column}] = {value}")
        for column, value in enumerate(x, start=1):
            if value not in _ALLOWED_VALUES:
                problems.append(f"x[{column}] = {value}")
        if problems:
            raise ValueError(
                "Допустимы только значения 0 и 1. Недопустимые элементы:\n"
                + "\n".join(problems)
            )

        return StartInput(rows=rows, x=x, mode=CalculationMode(self._mode.get()))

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
        input_state = "normal" if presentation.mode_enabled else "disabled"
        self.rows_entry.configure(state=input_state)
        self.x_entry.configure(state=input_state)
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


__all__ = ["BfCalcWindow"]
