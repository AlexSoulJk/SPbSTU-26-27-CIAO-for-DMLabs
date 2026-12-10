from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import (
    CalculationMode,
    ControlsPresentation,
    DataPresentation,
    StartInput,
    StatusPresentation,
    StepKind,
)
from ..parsing import EXAMPLE_A, EXAMPLE_B, MAX_LEN, MAX_VALUE, MIN_VALUE, parse_list

CELL_W, CELL_H = 38, 32
LABEL_W = 36
ROW_H = CELL_H + 46
TOP = 6

C_SCANNED = "#9a9a9a"
C_ADDED = "#8fd18f"
C_POINTER = "#ffe08a"

_MODE_LABELS = {
    CalculationMode.STEP_BY_STEP: "Пошагово",
    CalculationMode.RUN_TO_COMPLETION: "До конца",
}

_DEFAULT_A, _DEFAULT_B = parse_list(EXAMPLE_A), parse_list(EXAMPLE_B)
_INITIAL_DATA = DataPresentation(_DEFAULT_A, _DEFAULT_B, (), 1, 1, 0, StepKind.INIT)
_INITIAL_CONTROLS = ControlsPresentation(
    init_enabled=True, next_enabled=False, inputs_enabled=True
)
_INITIAL_STATUS = StatusPresentation(
    "Введите списки A и B, выберите режим "
    "и нажмите «Загрузить»"
)


class _ListsView(ttk.LabelFrame):
    """Рисует списки A, B и C на чёрном Canvas примитивами из отчёта."""

    _NAMES = {1: "A:", 2: "B:", 3: "C:"}

    def __init__(self, master: tk.Misc, title: str) -> None:
        super().__init__(master, text=title)
        self._canvas = tk.Canvas(self, bg="black", highlightthickness=0)
        self._canvas.pack(padx=8, pady=8)
        self._cells: dict[int, list[str]] = {}

    def _cell(self, y: int, x: int, text: str, fill: str, fg: str, nil: bool) -> None:
        x0 = LABEL_W + (x - 1) * CELL_W
        y0 = TOP + (y - 1) * ROW_H
        self._canvas.create_rectangle(
            x0, y0, x0 + CELL_W, y0 + CELL_H,
            fill=fill, outline="#777777", dash=(3, 3) if nil else None,
        )
        self._canvas.create_text(
            x0 + CELL_W / 2, y0 + CELL_H / 2,
            text=text, font=("TkDefaultFont", 11), fill=fg,
        )

    def draw_list(self, values: tuple[int, ...], n: int, y: int, *, nil: bool) -> None:
        """Ряд ячеек со значениями L[1..n] в строке y; у A и B в конце — nil."""

        y0 = TOP + (y - 1) * ROW_H
        self._canvas.create_text(
            LABEL_W / 2, y0 + CELL_H / 2,
            text=self._NAMES[y], font=("TkDefaultFont", 11, "bold"), fill="white",
        )
        texts = [str(value) for value in values[:n]]
        if nil:
            texts.append("nil")
        self._cells[y] = texts
        for x, text in enumerate(texts, 1):
            self._cell(y, x, text, "black", "white", nil and x == len(texts))

    def paint(self, y: int, x1: int, x2: int, color: str) -> None:
        """Закрашивает ячейки x1..x2 строки y."""

        texts = self._cells[y]
        for x in range(max(x1, 1), min(x2, len(texts)) + 1):
            self._cell(y, x, texts[x - 1], color, "black", False)

    def pointer(self, y: int, x: int, label: str) -> None:
        """Стрелка с подписью к ячейке x строки y."""

        cx = LABEL_W + (x - 0.5) * CELL_W
        y0 = TOP + (y - 1) * ROW_H + CELL_H
        self._canvas.create_line(
            cx, y0 + 26, cx, y0 + 3, arrow=tk.LAST, fill=C_POINTER, width=2
        )
        self._canvas.create_text(
            cx, y0 + 37, text=label, font=("TkDefaultFont", 11, "bold"), fill=C_POINTER
        )

    def draw(self, data: DataPresentation) -> None:
        a, b, q = data.a, data.b, data.q
        columns = max(len(a) + 1, len(b) + 1, len(a) + len(b), 1)
        canvas = self._canvas
        canvas.config(
            width=LABEL_W + columns * CELL_W + 4, height=3 * ROW_H + TOP + 2
        )
        canvas.delete("all")
        self._cells.clear()
        self.draw_list(a, len(a), 1, nil=True)
        self.draw_list(b, len(b), 2, nil=True)
        self.draw_list(data.c, q, 3, nil=False)
        self.paint(1, 1, data.pa - 1, C_SCANNED)
        self.paint(2, 1, data.pb - 1, C_SCANNED)
        if q and data.kind not in (StepKind.INIT, StepKind.END):
            self.paint(3, q, q, C_ADDED)
        self.pointer(1, data.pa, "pa")
        self.pointer(2, data.pb, "pb")
        if q:
            self.pointer(3, q, "e")


class MergeWindow(ttk.Frame, BaseWindow):
    """Отображает presentation-DTO и предоставляет чистые источники событий."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)
        self._build_input_section()
        self._status = ttk.Label(self, font=("TkDefaultFont", 11, "bold"))
        self._status.grid(row=1, column=0, sticky="w", pady=(10, 0))
        self._build_presentation_section()
        self._build_action_section()
        self._apply_initial_config()

    def _build_input_section(self) -> None:
        """Поля ввода, из которых формируется StartInput."""

        box = ttk.LabelFrame(
            self, text="Множества A и B (по возрастанию, без повторов)"
        )
        box.grid(row=0, column=0, sticky="w")
        fields = ttk.Frame(box)
        fields.pack(side="left", padx=6, pady=6, anchor="n")
        self._a_entry = self._make_entry(fields, 0, "A:", EXAMPLE_A)
        self._b_entry = self._make_entry(fields, 1, "B:", EXAMPLE_B)
        side = ttk.Frame(box)
        side.pack(side="left", padx=6, pady=6, anchor="n")
        self._mode = tk.StringVar(value=CalculationMode.STEP_BY_STEP.value)
        self._mode_buttons: list[ttk.Radiobutton] = []
        for mode, label in _MODE_LABELS.items():
            button = ttk.Radiobutton(
                side, text=label, value=mode.value, variable=self._mode
            )
            button.pack(anchor="w")
            self._mode_buttons.append(button)
        self.init_button = ttk.Button(side, text="Загрузить / начать заново")
        self.init_button.pack(anchor="w", pady=6)
        ttk.Label(
            side,
            justify="left",
            text=(
                "Числа через пробел, запятую или «;».\n"
                f"До {MAX_LEN} элементов в списке, значения {MIN_VALUE}…{MAX_VALUE}."
            ),
        ).pack(anchor="w")

    @staticmethod
    def _make_entry(master: tk.Misc, row: int, label: str, text: str) -> ttk.Entry:
        ttk.Label(master, text=label).grid(row=row, column=0, padx=(0, 4), pady=3)
        entry = ttk.Entry(master, width=36, font=("Courier", 11))
        entry.insert(0, text)
        entry.grid(row=row, column=1, pady=3)
        return entry

    def _build_presentation_section(self) -> None:
        """Ряды ячеек A, B и C."""

        self._lists_view = _ListsView(self, "Слияние: C = A ∪ B")
        self._lists_view.grid(row=2, column=0, sticky="w", pady=4)

    def _build_action_section(self) -> None:
        """Источник внешней команды View-автомата: следующий шаг."""

        controls = ttk.Frame(self)
        controls.grid(row=3, column=0, sticky="w", pady=(10, 0))
        self.next_button = ttk.Button(controls, text="Шаг ▶")
        self.next_button.grid(row=0, column=0)

    def _apply_initial_config(self) -> None:
        """Инициализирует окно через те же каналы, что и команды View."""

        self.render_data(_INITIAL_DATA)
        self.render_controls(_INITIAL_CONTROLS)
        self.render_status(_INITIAL_STATUS)

    def read_start_input(self) -> StartInput:
        """Снимает списки и режим из полей ввода в момент UI-события."""

        return StartInput(
            parse_list(self._a_entry.get(), "A"),
            parse_list(self._b_entry.get(), "B"),
            CalculationMode(self._mode.get()),
        )

    def render_data(self, presentation: DataPresentation) -> None:
        self._lists_view.draw(presentation)

    def render_controls(self, presentation: ControlsPresentation) -> None:
        self._set_button(self.init_button, presentation.init_enabled)
        self._set_button(self.next_button, presentation.next_enabled)
        for entry in (self._a_entry, self._b_entry):
            entry.configure(
                state="normal" if presentation.inputs_enabled else "disabled"
            )
        for button in self._mode_buttons:
            self._set_button(button, presentation.inputs_enabled)

    def render_status(self, presentation: StatusPresentation) -> None:
        self._status.configure(text=presentation.text)

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message, parent=self)

    @staticmethod
    def _set_button(button: ttk.Widget, enabled: bool) -> None:
        button.state(["!disabled"] if enabled else ["disabled"])


__all__ = ["MergeWindow"]
