from __future__ import annotations

import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from .contracts import (
    MAX_HEAP_SIZE,
    CalculationMode,
    ControlsPresentation,
    DataPresentation,
    StartInput,
    StatusPresentation,
)

INITIAL_VALUES = (16, 14, 10, 8, 7, 9, 3, 2, 4, 1)
INITIAL_INDEX = 9
INITIAL_KEY = 15

COLUMNS = (
    ("step", "Шаг", 50),
    ("swap", "Обмен", 130),
    ("moved", "Значения", 90),
    ("index", "i после", 70),
    ("array", "Массив A", 300),
)


@dataclass(frozen=True, slots=True)
class _InitialWindowConfig:

    data: DataPresentation
    controls: ControlsPresentation
    status: StatusPresentation


_INITIAL_WINDOW_CONFIG = _InitialWindowConfig(
    data=DataPresentation(INITIAL_VALUES, INITIAL_INDEX, INITIAL_KEY, (), False),
    controls=ControlsPresentation(True, True, False, False, False, False),
    status=StatusPresentation("Введите кучу, индекс и ключ"),
)


def _format_array(values: tuple[int, ...], selected: int | None = None) -> str:
    rendered = [
        f"[{value}]" if position == selected else str(value)
        for position, value in enumerate(values, start=1)
    ]
    return "[" + ", ".join(rendered) + "]"


class _HeapDataControl(ttk.Frame):

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        self._array = ttk.Label(self)
        self._array.grid(row=0, column=0, pady=(0, 4))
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
            height=8,
        )
        for key, title, width in COLUMNS:
            self._tree.heading(key, text=title)
            self._tree.column(key, width=width, anchor="center")
        scroll = ttk.Scrollbar(table, orient="vertical", command=self._tree.yview)
        self._tree.configure(yscrollcommand=scroll.set)
        self._tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

    def render(self, presentation: DataPresentation) -> None:

        self._array.configure(
            text=_format_array(presentation.values, presentation.index)
        )
        result = "; fail" if presentation.failed else ""
        self._details.configure(
            text=(
                f"k: {presentation.key}; i: {presentation.index}; "
                f"обменов: {len(presentation.steps)}{result}"
            )
        )
        self._tree.delete(*self._tree.get_children())
        for number, step in enumerate(presentation.steps, start=1):
            moved = step.values[step.parent - 1]
            displaced = step.values[step.child - 1]
            self._tree.insert(
                "",
                "end",
                values=(
                    number,
                    f"A[{step.child}] ↔ A[{step.parent}]",
                    f"{moved} ↔ {displaced}",
                    step.parent,
                    _format_array(step.values, step.parent),
                ),
            )
        children = self._tree.get_children()
        if children:
            self._tree.see(children[-1])


class MaxHeapWindow(ttk.Frame, BaseWindow):

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self._build_input_section(INITIAL_VALUES, INITIAL_INDEX, INITIAL_KEY)
        self._build_presentation_section()
        self._build_action_section()
        self._apply_initial_config(_INITIAL_WINDOW_CONFIG)

    def _build_input_section(
        self,
        values: tuple[int, ...],
        index: int,
        key: int,
    ) -> None:

        input_frame = ttk.Frame(self)
        input_frame.grid(row=0, column=0, sticky="ew")
        input_frame.columnconfigure(1, weight=1)

        ttk.Label(input_frame, text="Куча A:").grid(row=0, column=0, sticky="w")
        self._values = tk.StringVar(master=self, value=", ".join(map(str, values)))
        self.values_entry = ttk.Entry(input_frame, textvariable=self._values)
        self.values_entry.grid(row=0, column=1, padx=8, sticky="ew")

        ttk.Label(input_frame, text="Индекс i:").grid(row=1, column=0, sticky="w")
        self._index = tk.StringVar(master=self, value=str(index))
        self.index_entry = ttk.Entry(input_frame, textvariable=self._index)
        self.index_entry.grid(row=1, column=1, padx=8, pady=(6, 0), sticky="ew")

        ttk.Label(input_frame, text="Ключ k:").grid(row=2, column=0, sticky="w")
        self._key = tk.StringVar(master=self, value=str(key))
        self.key_entry = ttk.Entry(input_frame, textvariable=self._key)
        self.key_entry.grid(row=2, column=1, padx=8, pady=(6, 0), sticky="ew")

        ttk.Label(input_frame, text="Режим:").grid(row=3, column=0, sticky="w")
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
        self.mode_box.grid(row=3, column=1, padx=8, pady=(6, 0), sticky="ew")

    def _build_presentation_section(self) -> None:

        self._data_control = _HeapDataControl(self)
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

        tokens = self._values.get().replace(",", " ").split()
        values = tuple(int(token) for token in tokens)
        if not 1 <= len(values) <= MAX_HEAP_SIZE:
            raise ValueError(f"Размер кучи должен быть от 1 до {MAX_HEAP_SIZE}")
        for position in range(2, len(values) + 1):
            if values[position // 2 - 1] < values[position - 1]:
                raise ValueError(
                    f"A не является max-кучей: A[{position // 2}] < A[{position}]"
                )

        index = int(self._index.get())
        if not 1 <= index <= len(values):
            raise ValueError(f"Индекс i должен быть от 1 до {len(values)}")

        return StartInput(
            values=values,
            index=index,
            key=int(self._key.get()),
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
        input_state = "normal" if presentation.mode_enabled else "disabled"
        self.values_entry.configure(state=input_state)
        self.index_entry.configure(state=input_state)
        self.key_entry.configure(state=input_state)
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


__all__ = ["MaxHeapWindow"]