"""Tkinter-окно для ввода W и показа матриц T и Π."""

from __future__ import annotations

import math
import tkinter as tk
from math import inf
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import ControlsPresentation, FloydSnapshot, SnapshotPhase, StartInput, StatusPresentation


EXAMPLE_MATRIX = "0 4 10\n∞ 0 -2\n∞ ∞ 0"


def parse_matrix(text: str) -> tuple[tuple[float, ...], ...]:
    """Читает квадратную матрицу; ∞ означает отсутствие дуги."""

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not 1 <= len(lines) <= 8:
        raise ValueError("Матрица должна содержать от 1 до 8 строк")
    rows: list[tuple[float, ...]] = []
    for number, line in enumerate(lines, 1):
        tokens = line.replace(",", " ").split()
        if len(tokens) != len(lines):
            raise ValueError(f"Строка {number}: нужно {len(lines)} значений")
        values: list[float] = []
        for token in tokens:
            if token.lower() in {"∞", "inf", "+inf", "-"}:
                values.append(inf)
            else:
                try:
                    value = float(token)
                except ValueError as error:
                    raise ValueError(f"Строка {number}: неверное число «{token}»") from error
                if not math.isfinite(value):
                    raise ValueError(f"Строка {number}: допускается только конечное число или ∞")
                values.append(value)
        rows.append(tuple(values))
    return tuple(rows)


def _format(value: float) -> str:
    return "∞" if value == inf else f"{value:g}"


class FloydWindow(ttk.Frame, BaseWindow):
    """Показывает копии данных из View и не знает о Runtime."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)
        ttk.Label(self, text="Матрица W: строки — начала дуг, столбцы — концы; ∞ — нет дуги").grid(row=0, column=0, sticky="w")
        self.matrix_input = tk.Text(self, width=44, height=8)
        self.matrix_input.grid(row=1, column=0, sticky="ew", pady=(4, 8))
        self.matrix_input.insert("1.0", EXAMPLE_MATRIX)
        actions = ttk.Frame(self)
        actions.grid(row=2, column=0, sticky="w")
        self.start_button = ttk.Button(actions, text="Начать")
        self.start_button.grid(row=0, column=0, padx=(0, 8))
        self.next_button = ttk.Button(actions, text="Следующий шаг", state="disabled")
        self.next_button.grid(row=0, column=1, padx=(0, 8))
        self.auto_button = ttk.Button(actions, text="До конца", state="disabled")
        self.auto_button.grid(row=0, column=2, padx=(0, 8))
        self.reset_button = ttk.Button(actions, text="Сброс")
        self.reset_button.grid(row=0, column=3)
        self.status_label = ttk.Label(self)
        self.status_label.grid(row=3, column=0, sticky="w", pady=(8, 0))
        matrices = ttk.Frame(self)
        matrices.grid(row=4, column=0, sticky="nw", pady=10)
        self.distance_frame = ttk.LabelFrame(matrices, text="T — расстояния", padding=6)
        self.distance_frame.grid(row=0, column=0, sticky="n", padx=(0, 12))
        self.predecessor_frame = ttk.LabelFrame(matrices, text="Π — предшественники", padding=6)
        self.predecessor_frame.grid(row=0, column=1, sticky="n")
        self._distance_cells: dict[tuple[int, int], tk.Label] = {}
        self._predecessor_cells: dict[tuple[int, int], tk.Label] = {}
        self.reset()

    def reset(self) -> None:
        self._draw_matrix(self.distance_frame, self._distance_cells, (), {})
        self._draw_matrix(self.predecessor_frame, self._predecessor_cells, (), {})
        self.render_status(StatusPresentation("Введите матрицу и нажмите «Начать»"))
        self.render_controls(ControlsPresentation(True, False, False))

    def read_start_input(self) -> StartInput:
        return StartInput(parse_matrix(self.matrix_input.get("1.0", "end")))

    def render_controls(self, controls: ControlsPresentation) -> None:
        self.start_button.configure(state="normal" if controls.start_enabled else "disabled")
        self.next_button.configure(state="normal" if controls.next_enabled else "disabled")
        self.auto_button.configure(state="normal" if controls.auto_enabled else "disabled")

    @staticmethod
    def _draw_matrix(
        frame: ttk.LabelFrame,
        cells: dict[tuple[int, int], tk.Label],
        matrix: tuple[tuple[float, ...], ...],
        highlights: dict[tuple[int, int], str],
    ) -> None:
        size = len(matrix)
        if len(cells) != size * size:
            for child in frame.winfo_children():
                child.destroy()
            cells.clear()
            for column in range(size):
                tk.Label(frame, text=str(column + 1), width=7, fg="#555").grid(row=0, column=column + 1)
            for row in range(size):
                tk.Label(frame, text=str(row + 1), width=3, fg="#555").grid(row=row + 1, column=0)
                for column in range(size):
                    cell = tk.Label(frame, width=7, relief="solid", borderwidth=1)
                    cell.grid(row=row + 1, column=column + 1, padx=1, pady=1)
                    cells[row, column] = cell
        for row, values in enumerate(matrix):
            for column, value in enumerate(values):
                cells[row, column].configure(
                    text=_format(value), bg=highlights.get((row, column), "white")
                )

    def render_distances(self, snapshot: FloydSnapshot) -> None:
        highlights: dict[tuple[int, int], str] = {}
        if snapshot.phase is SnapshotPhase.STEP:
            i, j, k = snapshot.i - 1, snapshot.j - 1, snapshot.k - 1
            highlights[(j, i)] = "#bbdefb"
            highlights[(i, k)] = "#bbdefb"
            highlights[(j, k)] = "#ffcc80"
        elif snapshot.phase is SnapshotPhase.NEGATIVE_CYCLE:
            j = snapshot.j - 1
            highlights[(j, j)] = "#ef9a9a"
        self._draw_matrix(self.distance_frame, self._distance_cells, snapshot.distances, highlights)

    def render_predecessors(self, snapshot: FloydSnapshot) -> None:
        self._draw_matrix(self.predecessor_frame, self._predecessor_cells, snapshot.predecessors, {})

    def render_status(self, status: StatusPresentation) -> None:
        self.status_label.configure(text=status.text)

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message)
