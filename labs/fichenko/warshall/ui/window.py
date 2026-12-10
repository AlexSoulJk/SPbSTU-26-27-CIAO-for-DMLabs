"""Tkinter Window лабораторной «Алгоритм Уоршалла» без доступа к Runtime.

Window только рисует presentation-DTO, которые присылает View, и предоставляет
кнопки как источники событий. Режим вычисления («Пошагово» / «До конца»)
выбирается переключателем и уходит во View вместе с матрицей в ``StartInput``.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import (
    CalculationMode,
    ControlsPresentation,
    DataPresentation,
    Matrix,
    StartInput,
    StatusPresentation,
    StepKind,
)
from ..parsing import EXAMPLE_RELATION, parse_relation

HEAD = 30

C_UPDATE = "#8fd18f"
C_KEEP = "#ffe08a"
C_SRC = "#a9d4ff"
C_PIVOT = "#3a3a3a"

_MODE_LABELS = {
    CalculationMode.STEP_BY_STEP: "Пошагово",
    CalculationMode.RUN_TO_COMPLETION: "До конца",
}

_INITIAL_RELATION = parse_relation(EXAMPLE_RELATION)
_INITIAL_DATA = DataPresentation(
    _INITIAL_RELATION, _INITIAL_RELATION, StepKind.INIT, 0, 0, 0
)
_INITIAL_CONTROLS = ControlsPresentation(
    init_enabled=True, next_enabled=False, inputs_enabled=True
)
_INITIAL_STATUS = StatusPresentation(
    "Введите матрицу, выберите режим "
    "и нажмите «Загрузить»"
)


class _MatrixView(ttk.LabelFrame):
    """Рисует матрицу из 0 и 1 на чёрном Canvas с подсветкой ячеек."""

    def __init__(self, master: tk.Misc, title: str) -> None:
        super().__init__(master, text=title)
        self._canvas = tk.Canvas(self, bg="black", highlightthickness=0)
        self._canvas.pack(padx=8, pady=8)

    def draw(
        self,
        matrix: Matrix,
        *,
        kind: StepKind = StepKind.INIT,
        target: tuple[int, int] | None = None,
        sources: frozenset[tuple[int, int]] = frozenset(),
        pivot: int | None = None,
    ) -> None:
        size = len(matrix)
        cell_w, cell_h = (44, 32) if size <= 6 else (36, 26)
        canvas = self._canvas
        canvas.config(width=HEAD + size * cell_w + 2, height=HEAD + size * cell_h + 2)
        canvas.delete("all")
        font = ("TkDefaultFont", 11)
        bold = ("TkDefaultFont", 11, "bold")
        for number in range(1, size + 1):
            canvas.create_text(
                HEAD + (number - 0.5) * cell_w, HEAD / 2,
                text=str(number), font=bold, fill="white",
            )
            canvas.create_text(
                HEAD / 2, HEAD + (number - 0.5) * cell_h,
                text=str(number), font=bold, fill="white",
            )
        target_color = C_UPDATE if kind is StepKind.UPDATE else C_KEEP
        for row in range(1, size + 1):
            for col in range(1, size + 1):
                color, text_color = "black", "white"
                if pivot and (row == pivot or col == pivot):
                    color = C_PIVOT
                if (row, col) in sources:
                    color, text_color = C_SRC, "black"
                if target == (row, col):
                    color, text_color = target_color, "black"
                x0 = HEAD + (col - 1) * cell_w
                y0 = HEAD + (row - 1) * cell_h
                canvas.create_rectangle(
                    x0, y0, x0 + cell_w, y0 + cell_h, fill=color, outline="#777777"
                )
                canvas.create_text(
                    x0 + cell_w / 2, y0 + cell_h / 2,
                    text=str(matrix[row - 1][col - 1]), font=font, fill=text_color,
                )


class WarshallWindow(ttk.Frame, BaseWindow):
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
            self, text="Матрица отношения R (только 0 и 1, строка — с новой строки)"
        )
        box.grid(row=0, column=0, sticky="w")
        self._relation_text = tk.Text(box, width=44, height=7, font=("Courier", 11))
        self._relation_text.pack(side="left", padx=6, pady=6)
        self._relation_text.insert("1.0", EXAMPLE_RELATION)
        side = ttk.Frame(box)
        side.pack(side="left", padx=6, anchor="n", pady=6)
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
                "Числа в строке: через пробел, запятую,\n"
                "«;» или слитно: 010. Элементов не больше 10."
            ),
        ).pack(anchor="w")

    def _build_presentation_section(self) -> None:
        """Матрицы R и T рядом друг с другом."""

        middle = ttk.Frame(self)
        middle.grid(row=2, column=0, sticky="w", pady=4)
        self._relation_view = _MatrixView(middle, "R — исходное отношение")
        self._relation_view.pack(side="left", anchor="n", padx=(0, 8))
        self._matrix_view = _MatrixView(middle, "T — текущая матрица (замыкание)")
        self._matrix_view.pack(side="left", anchor="n")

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
        """Снимает матрицу и режим из полей ввода в момент UI-события."""

        return StartInput(
            parse_relation(self._relation_text.get("1.0", "end")),
            CalculationMode(self._mode.get()),
        )

    def render_data(self, presentation: DataPresentation) -> None:
        self._relation_view.draw(presentation.relation)
        kind = presentation.kind
        if kind in (StepKind.UPDATE, StepKind.KEEP):
            i, j, k = presentation.i, presentation.j, presentation.k
            self._matrix_view.draw(
                presentation.matrix,
                kind=kind,
                target=(j, k),
                sources=frozenset({(j, i), (i, k)}),
                pivot=i,
            )
        else:
            self._matrix_view.draw(presentation.matrix, kind=kind)

    def render_controls(self, presentation: ControlsPresentation) -> None:
        self._set_button(self.init_button, presentation.init_enabled)
        self._set_button(self.next_button, presentation.next_enabled)
        self._relation_text.configure(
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


__all__ = ["WarshallWindow"]
