"""Tkinter-окно визуализатора Флойда - Уоршелла."""

from __future__ import annotations
import tkinter as tk
from tkinter import messagebox, ttk
from ciao.visualization import BaseWindow, UIErrorInfo
from ..contracts import (
    CalculationMode,
    ControlsPresentation,
    FloydFrame,
    FramePhase,
    Matrix,
    StartRequest,
    Weight,
)
from ..model import DEFAULT_MATRIX, parse_matrix


MODE_LABELS = {
    "По шагам": CalculationMode.STEP_BY_STEP,
    "Автоматически": CalculationMode.AUTOMATIC,
}

C_BACKGROUND = "#f4f6fa"
C_BORDER = "#d8dee9"
C_TEXT = "#172033"
C_MUTED = "#596579"
C_OPERAND = "#a7c7e7"
C_CHECKED = "#f6c177"
C_CHANGED = "#a8d5ba"
C_NEGATIVE = "#efb0b0"


class _MatrixBoard(ttk.Frame):
    """Одна прокручиваемая матрица на Canvas."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.canvas = tk.Canvas(
            self,
            width=430,
            height=270,
            background=C_BACKGROUND,
            highlightthickness=1,
            highlightbackground=C_BORDER,
        )
        self.canvas.grid(row=0, column=0, sticky="nsew")
        horizontal = ttk.Scrollbar(self, orient="horizontal", command=self.canvas.xview)
        horizontal.grid(row=1, column=0, sticky="ew", pady=(5, 0))
        vertical = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        vertical.grid(row=0, column=1, sticky="ns", padx=(5, 0))
        self.canvas.configure(
            xscrollcommand=horizontal.set,
            yscrollcommand=vertical.set,
        )

    @staticmethod
    def _format_distance(value: Weight) -> str:
        return "∞" if value is None else str(value)

    @staticmethod
    def _format_predecessor(value: int | None) -> str:
        return "-" if value is None else str(value + 1)

    def clear(self, message: str) -> None:
        self.canvas.delete("all")
        self.canvas.create_text(
            340,
            112,
            text=message,
            fill=C_MUTED,
            font=("Segoe UI", 12, "italic"),
        )
        self.canvas.configure(scrollregion=(0, 0, 680, 230))

    def render(
        self,
        matrix: Matrix,
        highlights: dict[tuple[int, int], str],
        *,
        predecessors: bool = False,
    ) -> None:
        canvas = self.canvas
        canvas.delete("all")
        size = len(matrix)
        cell_width = 68
        cell_height = 42
        left = 46
        top = 28
        gap = 4

        canvas.create_text(
            left / 2,
            top / 2,
            text="i / j",
            fill=C_MUTED,
            font=("Segoe UI", 9),
        )
        for column in range(size):
            x0 = left + column * (cell_width + gap)
            canvas.create_text(
                x0 + cell_width / 2,
                top / 2,
                text=str(column + 1),
                fill=C_MUTED,
                font=("Segoe UI", 9, "bold"),
            )

        for row in range(size):
            y0 = top + row * (cell_height + gap)
            canvas.create_text(
                left / 2,
                y0 + cell_height / 2,
                text=str(row + 1),
                fill=C_MUTED,
                font=("Segoe UI", 9, "bold"),
            )
            for column, value in enumerate(matrix[row]):
                x0 = left + column * (cell_width + gap)
                x1 = x0 + cell_width
                y1 = y0 + cell_height
                text = (
                    self._format_predecessor(value)
                    if predecessors
                    else self._format_distance(value)
                )
                canvas.create_rectangle(
                    x0,
                    y0,
                    x1,
                    y1,
                    fill=highlights.get((row, column), "white"),
                    outline=C_BORDER,
                    width=1,
                )
                canvas.create_text(
                    (x0 + x1) / 2,
                    (y0 + y1) / 2,
                    text=text,
                    fill=C_TEXT,
                    font=("Consolas", 11, "bold"),
                )

        required_width = left + size * (cell_width + gap) + 18
        required_height = top + size * (cell_height + gap) + 18
        canvas.configure(
            scrollregion=(0, 0, max(600, required_width), max(230, required_height))
        )


class FloydWarshallWindow(ttk.Frame, BaseWindow):
    """Окно содержит только Tkinter-виджеты и отображает кадры от View."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=16)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        self._mode_var = tk.StringVar(self, value="По шагам")
        self._title_var = tk.StringVar(self, value="Ожидание запуска")
        self._message_var = tk.StringVar(
            self,
            value="Введите матрицу весов и выберите режим выполнения.",
        )
        self._stats_var = tk.StringVar(self, value="Проверок: 0")

        self._build_header()
        self._build_input_panel()
        self._build_matrix_panel()
        self._build_explanation_panel()
        self._build_buttons()

        empty_message = "После запуска здесь появятся матрицы алгоритма."
        self._distance_board.clear(empty_message)
        self._predecessor_board.clear(empty_message)
        self.render_controls(ControlsPresentation(True, False, False, True, True))

    def _build_header(self) -> None:
        header = ttk.Frame(self)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ttk.Label(
            header,
            text="Алгоритм Флойда - Уоршелла",
            font=("Segoe UI", 18, "bold"),
        ).pack(anchor="w")

    def _build_input_panel(self) -> None:
        panel = ttk.LabelFrame(self, text="Параметры запуска", padding=10)
        panel.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        panel.columnconfigure(0, weight=1)

        ttk.Label(panel, text="Матрица весов:").grid(row=0, column=0, sticky="w")
        input_row = ttk.Frame(panel)
        input_row.grid(row=1, column=0, sticky="ew", pady=(5, 0))
        input_row.columnconfigure(0, weight=1)

        self._matrix_input = tk.Text(
            input_row,
            height=4,
            width=42,
            wrap="none",
            font=("Consolas", 10),
            padx=7,
            pady=6,
            undo=True,
            background="white",
            highlightthickness=1,
            highlightbackground=C_BORDER,
            highlightcolor="#477da8",
            relief="flat",
        )
        self._matrix_input.insert("1.0", DEFAULT_MATRIX)
        self._matrix_input.grid(row=0, column=0, sticky="ew")

        options = ttk.Frame(input_row)
        options.grid(row=0, column=1, sticky="ne", padx=(18, 0))
        ttk.Label(options, text="Режим:").pack(anchor="w")
        self._mode_box = ttk.Combobox(
            options,
            textvariable=self._mode_var,
            values=tuple(MODE_LABELS),
            state="readonly",
            width=17,
        )
        self._mode_box.pack(anchor="w", pady=(5, 0))
        ttk.Label(
            options,
            text="∞ - нет дуги\nЦелые веса, до 8 вершин",
            justify="left",
            foreground=C_MUTED,
        ).pack(anchor="w", pady=(8, 0))

    def _build_matrix_panel(self) -> None:
        panel = ttk.LabelFrame(self, text="Матрицы алгоритма", padding=10)
        panel.grid(row=2, column=0, sticky="nsew", pady=(0, 12))
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(0, weight=1)

        matrices = ttk.Frame(panel)
        matrices.grid(row=0, column=0, sticky="nsew")
        matrices.columnconfigure(0, weight=1, uniform="matrix")
        matrices.columnconfigure(1, weight=1, uniform="matrix")
        matrices.rowconfigure(0, weight=1)

        distance_panel = ttk.LabelFrame(
            matrices, text="D - расстояния", padding=6
        )
        distance_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        distance_panel.columnconfigure(0, weight=1)
        distance_panel.rowconfigure(0, weight=1)
        self._distance_board = _MatrixBoard(distance_panel)
        self._distance_board.grid(row=0, column=0, sticky="nsew")

        predecessor_panel = ttk.LabelFrame(
            matrices, text="Π - предшественники", padding=6
        )
        predecessor_panel.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        predecessor_panel.columnconfigure(0, weight=1)
        predecessor_panel.rowconfigure(0, weight=1)
        self._predecessor_board = _MatrixBoard(predecessor_panel)
        self._predecessor_board.grid(row=0, column=0, sticky="nsew")

        legend = ttk.Frame(panel)
        legend.grid(row=1, column=0, sticky="w", pady=(9, 0))
        for swatch, label in (
            (C_OPERAND, "слагаемые"),
            (C_CHECKED, "проверяемая ячейка"),
            (C_CHANGED, "улучшено"),
            (C_NEGATIVE, "отрицательный цикл"),
        ):
            chip = tk.Label(legend, width=2, background=swatch, relief="solid", bd=1)
            chip.pack(side="left", padx=(0, 4))
            ttk.Label(legend, text=label).pack(side="left", padx=(0, 13))

    def _build_explanation_panel(self) -> None:
        panel = ttk.LabelFrame(self, text="Шаг", padding=10)
        panel.grid(row=3, column=0, sticky="ew", pady=(0, 12))
        panel.columnconfigure(0, weight=1)
        ttk.Label(
            panel,
            textvariable=self._title_var,
            font=("Segoe UI", 11, "bold"),
        ).grid(row=0, column=0, sticky="w")
        ttk.Label(
            panel,
            textvariable=self._message_var,
            wraplength=820,
            justify="left",
        ).grid(row=1, column=0, sticky="w", pady=(4, 8))
        ttk.Label(
            panel,
            textvariable=self._stats_var,
            font=("Consolas", 10),
        ).grid(row=2, column=0, sticky="w")

    def _build_buttons(self) -> None:
        buttons = ttk.Frame(self)
        buttons.grid(row=4, column=0, sticky="ew")
        self.start_button = ttk.Button(buttons, text="Начать")
        self.next_button = ttk.Button(buttons, text="Следующая проверка")
        self.reset_button = ttk.Button(buttons, text="Сбросить")
        self.start_button.pack(side="left", padx=(0, 8))
        self.next_button.pack(side="left", padx=8)
        self.reset_button.pack(side="left", padx=8)

    def read_start_input(self) -> StartRequest:
        """Формирует DTO, ValueError будет показана через TkConnection."""

        weights = parse_matrix(self._matrix_input.get("1.0", "end-1c"))
        mode = MODE_LABELS[self._mode_var.get()]
        return StartRequest(weights=weights, mode=mode)

    @staticmethod
    def _display_weight(value: Weight) -> str:
        return "∞" if value is None else str(value)

    def render_frame(self, frame: FloydFrame) -> None:
        """Перерисовывает обе матрицы и выделяет элементы текущей проверки."""

        if frame.phase is FramePhase.RESET:
            empty_message = "После запуска здесь появятся матрицы алгоритма."
            self._distance_board.clear(empty_message)
            self._predecessor_board.clear(empty_message)
            self._title_var.set("Ожидание запуска")
            self._message_var.set("Введите матрицу весов и выберите режим выполнения.")
            self._stats_var.set("Проверок: 0")
            return

        if not frame.distances:
            self._distance_board.clear("Матрица расстояний не содержит данных.")
            self._predecessor_board.clear("Матрица предшественников не содержит данных.")
            return

        distance_highlights: dict[tuple[int, int], str] = {}
        predecessor_highlights: dict[tuple[int, int], str] = {}
        check = frame.check
        if check is not None:
            distance_highlights[(check.source, check.via)] = C_OPERAND
            distance_highlights[(check.via, check.target)] = C_OPERAND
            distance_highlights[(check.source, check.target)] = (
                C_CHANGED if check.changed else C_CHECKED
            )
            predecessor_highlights[(check.source, check.target)] = (
                C_CHANGED if check.changed else C_CHECKED
            )

        if frame.phase is FramePhase.NEGATIVE_CYCLE:
            for vertex in frame.negative_vertices:
                distance_highlights[(vertex, vertex)] = C_NEGATIVE
                predecessor_highlights[(vertex, vertex)] = C_NEGATIVE

        self._distance_board.render(frame.distances, distance_highlights)
        self._predecessor_board.render(
            frame.predecessors,
            predecessor_highlights,
            predecessors=True,
        )

        size = len(frame.distances)
        total = frame.total_checks
        self._stats_var.set(f"Проверок: {frame.checks_done} / {total}")

        if frame.phase is FramePhase.INITIAL:
            self._title_var.set("Матрицы инициализированы")
            self._message_var.set(
                "На диагонали учтён путь из вершины в саму себя длины 0. "
                "Матрица Π хранит предшественника на текущем известном пути. "
                "Теперь проверяем пути через промежуточные вершины."
            )
        elif frame.phase is FramePhase.STEP and check is not None:
            self._title_var.set(
                f"Проверка {frame.checks_done} из {total}: "
                f"k = {check.via + 1}, i = {check.source + 1}, j = {check.target + 1}"
            )
            if check.left is None or check.right is None:
                explanation = (
                    f"Путь {check.source + 1} -> {check.target + 1} через "
                    f"вершину {check.via + 1} невозможен: один из участков имеет вес ∞."
                )
            else:
                old = self._display_weight(check.previous)
                candidate = self._display_weight(check.candidate)
                result = self._display_weight(check.result)
                explanation = (
                    f"D[{check.source + 1}, {check.target + 1}] = "
                    f"min({old}, {check.left} + {check.right}) = {result}. "
                )
                explanation += (
                    "Расстояние улучшено, предшественник обновлён."
                    if check.changed
                    else f"Новый путь не короче (кандидат: {candidate})."
                )
            self._message_var.set(explanation)
        elif frame.phase is FramePhase.FINISHED:
            self._title_var.set("Вычисление завершено")
            self._message_var.set(
                f"Проверены все {size}³ = {total} вариантов. "
                "Матрица D содержит кратчайшие расстояния между всеми достижимыми парами, "
                "а Π позволяет определить предшественников на этих путях."
            )
        elif frame.phase is FramePhase.NEGATIVE_CYCLE:
            vertices = ", ".join(str(vertex + 1) for vertex in frame.negative_vertices)
            self._title_var.set("Обнаружен отрицательный цикл")
            self._message_var.set(
                f"Отрицательный цикл затрагивает вершины: {vertices}. "
                "При наличии такого цикла конечные кратчайшие расстояния для затронутых пар "
                "не определены. Матрицы показаны как результат выполненных проверок."
            )

    def render_controls(self, presentation: ControlsPresentation) -> None:
        self.start_button.configure(
            state="normal" if presentation.start_enabled else "disabled"
        )
        self.next_button.configure(
            state="normal" if presentation.next_enabled else "disabled"
        )
        self.reset_button.configure(
            state="normal" if presentation.reset_enabled else "disabled"
        )
        self._matrix_input.configure(
            state="normal" if presentation.inputs_enabled else "disabled"
        )
        self._mode_box.configure(
            state="readonly" if presentation.mode_enabled else "disabled"
        )

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message, parent=self)


__all__ = ["FloydWarshallWindow", "MODE_LABELS"]
