"""Рисует один и тот же взвешенный граф во всех кадрах."""

import math
import tkinter as tk
from tkinter import font

from ..contracts import Matrix, PrimSnapshot, format_weight
from ..parsing import EXAMPLE_MATRIX, parse_input


NAVY = "#173653"
TEAL = "#087F78"
SOFT_TEAL = "#DDF4F0"
EDGE = "#A1AFBE"
INK = "#263B4B"
EXAMPLE = parse_input(EXAMPLE_MATRIX, "1").matrix
_EXAMPLE_POSITIONS = ((0.11, 0.53), (0.36, 0.18), (0.39, 0.84), (0.69, 0.18), (0.88, 0.74))


class GraphCanvas(tk.Canvas):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, width=620, height=324, background="#FFFFFF", highlightthickness=0)
        self._matrix: Matrix = ()
        self._frame: PrimSnapshot | None = None
        self._weights_font = font.nametofont("TkDefaultFont").copy()
        self.bind("<Configure>", lambda event: self._draw())

    def show(self, matrix: Matrix, snapshot: PrimSnapshot | None = None) -> None:
        self._matrix = matrix
        self._frame = snapshot
        self._draw()

    def _vertex_positions(self, size: int, width: int, height: int) -> list[tuple[float, float]]:
        if self._matrix == EXAMPLE:
            return [(x * width, y * height) for x, y in _EXAMPLE_POSITIONS]
        if size == 1:
            return [(width / 2, height / 2)]
        return [
            (width / 2 + (width / 2 - 54) * math.cos(angle),
             height / 2 + (height / 2 - 42) * math.sin(angle))
            for angle in (math.tau * i / size - math.pi / 2 for i in range(size))
        ]

    def _draw(self) -> None:
        self.delete("all")
        width, height = self.winfo_width(), self.winfo_height()
        if min(width, height) <= 1:
            return
        if not self._matrix:
            self.create_text(width / 2, height / 2, text="Загрузите матрицу, чтобы увидеть граф", fill=INK)
            return

        positions = self._vertex_positions(len(self._matrix), width, height)
        frame = self._frame
        included = frame.vertices if frame else frozenset()
        selected = {tuple(sorted(edge)) for edge in frame.edges} if frame else set()
        latest = tuple(sorted(frame.edges[-1])) if frame and frame.edges else None
        weights = []
        for i, row in enumerate(self._matrix):
            for j in range(i + 1, len(row)):
                if row[j] != math.inf:
                    edge = (i + 1, j + 1)
                    weights.append((edge in selected, edge == latest, i, j, format_weight(row[j])))

        for in_tree, is_new, i, j, _ in sorted(weights):
            color = NAVY if is_new else TEAL if in_tree else EDGE
            thickness = 5 if is_new else 3 if in_tree else 1
            self.create_line(*positions[i], *positions[j], fill=color, width=thickness)

        # Белая подложка сохраняет читаемость веса в местах пересечения рёбер.
        for in_tree, is_new, i, j, label in sorted(weights):
            x1, y1 = positions[i]
            x2, y2 = positions[j]
            span = max(math.hypot(x2 - x1, y2 - y1), 1)
            x = (x1 + x2) / 2 - 12 * (y2 - y1) / span
            y = (y1 + y2) / 2 + 12 * (x2 - x1) / span
            half_width = self._weights_font.measure(label) / 2 + 3
            self.create_rectangle(x - half_width, y - 9, x + half_width, y + 9, fill="white", outline="")
            self.create_text(x, y, text=label, fill=NAVY if is_new else TEAL if in_tree else INK,
                             font=self._weights_font)

        radius = 16
        for vertex, (x, y) in enumerate(positions, 1):
            color = TEAL if vertex in included else NAVY
            self.create_oval(x - radius, y - radius, x + radius, y + radius, outline=color,
                             fill=SOFT_TEAL if vertex in included else "white", width=2)
            self.create_text(x, y, text=str(vertex), fill=NAVY, font=("TkDefaultFont", 11, "bold"))
