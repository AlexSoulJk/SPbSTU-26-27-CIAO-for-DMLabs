"""Tkinter-окно: ввод графа и отображение снимков без доступа к Runtime."""

from __future__ import annotations

import math
import tkinter as tk
from math import inf
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import ControlsPresentation, GraphSnapshot, StartInput


EXAMPLE_EDGES = "1 2 4\n1 3 2\n2 3 1\n2 4 5\n3 4 8\n3 5 10\n4 5 2"


def parse_edges(vertex_count: int, source: int, text: str, *, directed: bool) -> StartInput:
    """Преобразует список рёбер в матрицу с нумерацией вершин от 1."""

    if not 1 <= vertex_count <= 30:
        raise ValueError("Число вершин должно быть от 1 до 30")
    if not 1 <= source <= vertex_count:
        raise ValueError("Источник должен быть номером вершины")
    weights = [[inf] * vertex_count for _ in range(vertex_count)]
    for line_number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != 3:
            raise ValueError(f"Строка {line_number}: ожидается «u v вес»")
        try:
            u, v = int(parts[0]), int(parts[1])
            weight = float(parts[2])
        except ValueError as error:
            raise ValueError(f"Строка {line_number}: неверное ребро") from error
        if not (1 <= u <= vertex_count and 1 <= v <= vertex_count) or u == v:
            raise ValueError(f"Строка {line_number}: неверные номера вершин")
        if not math.isfinite(weight) or weight < 0:
            raise ValueError("Вес каждого ребра должен быть конечным неотрицательным числом")
        weights[u - 1][v - 1] = min(weights[u - 1][v - 1], weight)
        if not directed:
            weights[v - 1][u - 1] = min(weights[v - 1][u - 1], weight)
    return StartInput(tuple(tuple(row) for row in weights), source)


def _number(value: float) -> str:
    return "∞" if value == inf else f"{value:g}"


class DijkstraWindow(ttk.Frame, BaseWindow):
    """Получает только presentation-команды View и отдаёт параметры формы."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        inputs = ttk.Frame(self)
        inputs.grid(row=0, column=0, sticky="ew")
        self._vertex_count = tk.StringVar(self, value="5")
        self._source = tk.StringVar(self, value="1")
        self._directed = tk.BooleanVar(self, value=False)
        ttk.Label(inputs, text="Вершин:").grid(row=0, column=0)
        ttk.Entry(inputs, textvariable=self._vertex_count, width=5).grid(row=0, column=1, padx=4)
        ttk.Label(inputs, text="Источник:").grid(row=0, column=2)
        ttk.Entry(inputs, textvariable=self._source, width=5).grid(row=0, column=3, padx=4)
        ttk.Checkbutton(inputs, text="Ориентированный граф", variable=self._directed).grid(row=0, column=4, padx=10)

        ttk.Label(self, text="Рёбра: по одному «u v вес» на строку").grid(row=1, column=0, sticky="w", pady=(8, 2))
        self.edges = tk.Text(self, height=7, width=40)
        self.edges.grid(row=2, column=0, sticky="nsew")
        self.edges.insert("1.0", EXAMPLE_EDGES)

        actions = ttk.Frame(self)
        actions.grid(row=3, column=0, sticky="w", pady=8)
        self.start_button = ttk.Button(actions, text="Начать")
        self.start_button.grid(row=0, column=0, padx=(0, 8))
        self.next_button = ttk.Button(actions, text="Следующий шаг", state="disabled")
        self.next_button.grid(row=0, column=1, padx=(0, 8))
        self.reset_button = ttk.Button(actions, text="Сброс")
        self.reset_button.grid(row=0, column=2)

        self.status = ttk.Label(self)
        self.status.grid(row=4, column=0, sticky="w")
        self.canvas = tk.Canvas(self, width=520, height=340, background="white")
        self.canvas.grid(row=5, column=0, sticky="nsew", pady=8)
        self.table = ttk.Treeview(self, columns=("vertex", "distance", "predecessor", "queue"), show="headings", height=6)
        for key, title in (("vertex", "Вершина"), ("distance", "T"), ("predecessor", "Π"), ("queue", "В Q")):
            self.table.heading(key, text=title)
            self.table.column(key, anchor="center", width=100)
        self.table.grid(row=6, column=0, sticky="ew")
        self.reset()

    def reset(self) -> None:
        self.canvas.delete("all")
        for item in self.table.get_children():
            self.table.delete(item)
        self.status.configure(text="Введите граф и нажмите «Начать»")
        self.render_controls(ControlsPresentation(True, False))

    def read_start_input(self) -> StartInput:
        return parse_edges(
            int(self._vertex_count.get()), int(self._source.get()),
            self.edges.get("1.0", "end"), directed=self._directed.get(),
        )

    def render_controls(self, controls: ControlsPresentation) -> None:
        self.start_button.configure(state="normal" if controls.start_enabled else "disabled")
        self.next_button.configure(state="normal" if controls.next_enabled else "disabled")

    def render_table(self, snapshot: GraphSnapshot) -> None:
        for item in self.table.get_children():
            self.table.delete(item)
        for index, (distance, predecessor, queued) in enumerate(
            zip(snapshot.distances, snapshot.predecessors, snapshot.in_queue), 1
        ):
            self.table.insert("", "end", values=(index, _number(distance), predecessor or "—", "да" if queued else "нет"))
        current = f"Обработана вершина {snapshot.current}" if snapshot.current else "Инициализация"
        remaining = any(queued and distance < inf for queued, distance in zip(snapshot.in_queue, snapshot.distances))
        self.status.configure(text=current if remaining else f"{current}. Алгоритм завершён")

    def render_graph(self, snapshot: GraphSnapshot) -> None:
        self.canvas.delete("all")
        n = len(snapshot.weights)
        center_x, center_y, radius = 260, 165, 125
        points = [
            (center_x + radius * math.cos(2 * math.pi * i / n - math.pi / 2),
             center_y + radius * math.sin(2 * math.pi * i / n - math.pi / 2))
            for i in range(n)
        ]
        for i in range(n):
            for j in range(n):
                weight = snapshot.weights[i][j]
                if weight == inf or i == j:
                    continue
                if i > j and snapshot.weights[j][i] == weight:
                    continue
                x1, y1 = points[i]
                x2, y2 = points[j]
                directed = snapshot.weights[j][i] != weight
                dx, dy = x2 - x1, y2 - y1
                length = math.hypot(dx, dy)
                ux, uy = dx / length, dy / length
                offset = 7 if snapshot.weights[j][i] < inf else 0
                ox, oy = -uy * offset, ux * offset
                self.canvas.create_line(
                    x1 + ux * 19 + ox, y1 + uy * 19 + oy,
                    x2 - ux * 19 + ox, y2 - uy * 19 + oy,
                    fill="#888", width=2, arrow=tk.LAST if directed else tk.NONE,
                )
                self.canvas.create_text(
                    (x1 + x2) / 2 + ox, (y1 + y2) / 2 + oy,
                    text=_number(weight), fill="#333", font=("TkDefaultFont", 10, "bold"),
                )
        for i, (x, y) in enumerate(points):
            fill = "#f5a623" if i + 1 == snapshot.current else "#79b6eb" if snapshot.in_queue[i] else "#9ad39a"
            self.canvas.create_oval(x - 19, y - 19, x + 19, y + 19, fill=fill, outline="#333")
            self.canvas.create_text(x, y, text=str(i + 1))

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message)
