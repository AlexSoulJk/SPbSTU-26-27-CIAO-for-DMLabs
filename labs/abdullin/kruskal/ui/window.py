"""Tkinter-окно для визуализации алгоритма Краскала."""

from __future__ import annotations

import math
import tkinter as tk
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import (
    CalculationMode,
    ControlsPresentation,
    Edge,
    KruskalSnapshot,
    StartInput,
)

EXAMPLE_EDGES = "1 2 1\n2 3 2\n1 3 3\n3 4 4\n1 4 5\n4 5 2\n2 5 6"


def parse_edges(vertex_count: int, text: str, mode: CalculationMode = CalculationMode.STEP_BY_STEP) -> StartInput:
    """Разбирает список рёбер формата «u v вес»."""

    if not 2 <= vertex_count <= 20:
        raise ValueError("Число вершин должно быть от 2 до 20")
    edges: list[Edge] = []
    for line_no, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != 3:
            raise ValueError(f"Строка {line_no}: ожидается «u v вес»")
        try:
            u, v = int(parts[0]), int(parts[1])
            weight = float(parts[2])
        except ValueError as error:
            raise ValueError(f"Строка {line_no}: неверный формат ребра") from error
        if not (1 <= u <= vertex_count and 1 <= v <= vertex_count) or u == v:
            raise ValueError(f"Строка {line_no}: неверные номера вершин")
        if not math.isfinite(weight):
            raise ValueError(f"Строка {line_no}: вес должен быть конечным числом")
        edges.append(Edge(u, v, weight))
    if not edges:
        raise ValueError("Введите хотя бы одно ребро")
    return StartInput(vertex_count, tuple(edges), mode)


class KruskalWindow(ttk.Frame, BaseWindow):
    """Отображает граф с рёбрами остова и таблицу отсортированных рёбер."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(6, weight=1)

        inputs = ttk.Frame(self)
        inputs.grid(row=0, column=0, sticky="w")
        ttk.Label(inputs, text="Вершин:").grid(row=0, column=0)
        self._vertex_var = tk.StringVar(self, value="5")
        self.vertex_entry = ttk.Entry(inputs, textvariable=self._vertex_var, width=6)
        self.vertex_entry.grid(row=0, column=1, padx=6)

        ttk.Label(self, text="Рёбра: по одному «u v вес» на строку").grid(row=1, column=0, sticky="w", pady=(8, 2))
        self.edges = tk.Text(self, height=6, width=42)
        self.edges.grid(row=2, column=0, sticky="ew")
        self.edges.insert("1.0", EXAMPLE_EDGES)

        mode_frame = ttk.Frame(self)
        mode_frame.grid(row=3, column=0, sticky="w", pady=(6, 0))
        ttk.Label(mode_frame, text="Режим:").grid(row=0, column=0, padx=(0, 6))
        self._mode_var = tk.StringVar(self, value=CalculationMode.STEP_BY_STEP.value)
        self.step_radio = ttk.Radiobutton(
            mode_frame,
            text="По шагам",
            variable=self._mode_var,
            value=CalculationMode.STEP_BY_STEP.value,
        )
        self.step_radio.grid(row=0, column=1, padx=(0, 8))
        self.auto_radio = ttk.Radiobutton(
            mode_frame,
            text="До конца",
            variable=self._mode_var,
            value=CalculationMode.RUN_TO_COMPLETION.value,
        )
        self.auto_radio.grid(row=0, column=2)

        actions = ttk.Frame(self)
        actions.grid(row=4, column=0, sticky="w", pady=8)
        self.start_button = ttk.Button(actions, text="Начать")
        self.start_button.grid(row=0, column=0, padx=(0, 8))
        self.next_button = ttk.Button(actions, text="Следующий шаг", state="disabled")
        self.next_button.grid(row=0, column=1, padx=(0, 8))
        self.reset_button = ttk.Button(actions, text="Сброс")
        self.reset_button.grid(row=0, column=2)

        self.status = ttk.Label(self, text="Введите граф и нажмите «Начать»")
        self.status.grid(row=5, column=0, sticky="w")

        self.canvas = tk.Canvas(self, width=540, height=320, background="white")
        self.canvas.grid(row=6, column=0, sticky="nsew", pady=8)

        self.table = ttk.Treeview(self, columns=("idx", "edge", "weight", "state"), show="headings", height=6)
        for key, title, width in (
            ("idx", "№", 50),
            ("edge", "Ребро", 120),
            ("weight", "Вес", 90),
            ("state", "Статус", 180),
        ):
            self.table.heading(key, text=title)
            self.table.column(key, anchor="center", width=width)
        self.table.grid(row=7, column=0, sticky="ew")
        self.reset()

    def reset(self) -> None:
        self.canvas.delete("all")
        for item in self.table.get_children():
            self.table.delete(item)
        self.status.configure(text="Введите граф и нажмите «Начать»")
        self.render_controls(ControlsPresentation(True, False, True, True))

    def read_start_input(self) -> StartInput:
        try:
            vertex_count = int(self._vertex_var.get().strip())
        except ValueError as error:
            raise ValueError("Число вершин должно быть целым") from error
        return parse_edges(
            vertex_count,
            self.edges.get("1.0", "end"),
            CalculationMode(self._mode_var.get()),
        )

    def render_controls(self, controls: ControlsPresentation) -> None:
        self.start_button.configure(state="normal" if controls.start_enabled else "disabled")
        self.next_button.configure(state="normal" if controls.next_enabled else "disabled")
        input_state = "normal" if controls.inputs_enabled else "disabled"
        self.vertex_entry.configure(state=input_state)
        self.edges.configure(state=input_state)
        mode_state = "normal" if controls.mode_enabled else "disabled"
        self.step_radio.configure(state=mode_state)
        self.auto_radio.configure(state=mode_state)

    def render_table(self, snapshot: KruskalSnapshot) -> None:
        for item in self.table.get_children():
            self.table.delete(item)
        mst_set = set(snapshot.mst_indices)
        rej_set = set(snapshot.rejected_indices)
        for idx, edge in enumerate(snapshot.edges):
            if idx == snapshot.added_index:
                state = "добавлено на шаге"
            elif idx in mst_set:
                state = "в остове T"
            elif idx in rej_set:
                state = "отброшено (цикл)"
            else:
                state = "ожидает"
            self.table.insert("", "end", values=(idx + 1, f"{edge.u} — {edge.v}", f"{edge.weight:g}", state))

        if snapshot.finished:
            self.status.configure(
                text=f"Вычисление завершено (рёбер в остове: {len(snapshot.mst_indices)}, "
                f"вес: {snapshot.total_weight:g}). Для нового запуска нажмите «Сброс»."
            )
        else:
            assert snapshot.added_index is not None
            e = snapshot.edges[snapshot.added_index]
            self.status.configure(
                text=f"Добавлено ребро ({e.u}, {e.v}) веса {e.weight:g}; "
                f"текущий вес остова: {snapshot.total_weight:g}"
            )

    def render_graph(self, snapshot: KruskalSnapshot) -> None:
        self.canvas.delete("all")
        n = snapshot.vertex_count
        cx, cy = 270, 160
        radius = 115
        coords: dict[int, tuple[float, float]] = {}
        for v in range(1, n + 1):
            angle = -math.pi / 2 + 2 * math.pi * (v - 1) / n
            coords[v] = (cx + radius * math.cos(angle), cy + radius * math.sin(angle))

        mst_set = set(snapshot.mst_indices)
        rej_set = set(snapshot.rejected_indices)

        for idx, edge in enumerate(snapshot.edges):
            x1, y1 = coords[edge.u]
            x2, y2 = coords[edge.v]
            if idx == snapshot.added_index:
                color, width, dash = "#1e88e5", 3.5, ()
            elif idx in mst_set:
                color, width, dash = "#2e7d32", 3.0, ()
            elif idx in rej_set:
                color, width, dash = "#e53935", 1.5, (4, 4)
            else:
                color, width, dash = "#b0bec5", 1.5, ()
            self.canvas.create_line(x1, y1, x2, y2, fill=color, width=width, dash=dash)
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            self.canvas.create_rectangle(mx - 10, my - 8, mx + 10, my + 8, fill="white", outline="")
            self.canvas.create_text(mx, my, text=f"{edge.weight:g}", font=("Segoe UI", 9))

        for v, (vx, vy) in coords.items():
            r = 16
            self.canvas.create_oval(vx - r, vy - r, vx + r, vy + r, fill="#fff8e1", outline="#37474f", width=2)
            self.canvas.create_text(vx, vy, text=str(v), font=("Segoe UI", 10, "bold"))

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror("Ошибка ввода", error.message)
