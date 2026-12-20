from __future__ import annotations

import math
import tkinter as tk
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import (
    ControlsPresentation,
    StartInput,
    StatusPresentation,
    TicksPresentation,
    TraversalMode,
    TraversalSnapshot,
)

EXAMPLE_EDGES = "1 2\n1 4\n2 3\n2 4\n3 4"


def parse_graph_input(
    vertex_count_text: str,
    start_vertex_text: str,
    edges_text: str,
    *,
    directed: bool,
    mode: TraversalMode,
) -> StartInput:
    try:
        p = int(vertex_count_text.strip())
        v = int(start_vertex_text.strip())
    except ValueError as error:
        raise ValueError("Число вершин p и начальная вершина v должны быть целыми числами") from error
    if not 1 <= p <= 20:
        raise ValueError("Число вершин p должно быть от 1 до 20")
    if not 1 <= v <= p:
        raise ValueError("Начальная вершина v должна быть в диапазоне 1..p")

    neighbors: list[set[int]] = [set() for _ in range(p)]
    edge_list: list[tuple[int, int]] = []
    for line_no, raw in enumerate(edges_text.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        parts = line.replace(",", " ").split()
        if len(parts) != 2:
            raise ValueError(f"Строка {line_no}: ожидается пара вершин «u w»")
        try:
            a, b = int(parts[0]), int(parts[1])
        except ValueError as error:
            raise ValueError(f"Строка {line_no}: номера вершин должны быть целыми числами") from error
        if not (1 <= a <= p and 1 <= b <= p) or a == b:
            raise ValueError(f"Строка {line_no}: допустимы различные вершины от 1 до {p}")
        if b not in neighbors[a - 1]:
            edge_list.append((a, b))
        neighbors[a - 1].add(b)
        if not directed:
            neighbors[b - 1].add(a)

    adj: list[int] = []
    first: list[int] = [1]
    for u_idx in range(p):
        sorted_nb = sorted(neighbors[u_idx])
        adj.extend(sorted_nb)
        first.append(len(adj) + 1)

    return StartInput(
        p=p,
        v=v,
        adj=tuple(adj),
        first=tuple(first),
        edges=tuple(edge_list),
        directed=directed,
        mode=mode,
    )


class TraversalWindow(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)

        params = ttk.Frame(self)
        params.grid(row=0, column=0, columnspan=2, sticky="ew")
        self._p_var = tk.StringVar(self, value="4")
        self._v_var = tk.StringVar(self, value="1")
        self._directed_var = tk.BooleanVar(self, value=False)
        self._mode_var = tk.StringVar(self, value=TraversalMode.BFS.value)

        ttk.Label(params, text="Вершин p:").grid(row=0, column=0, padx=(0, 4))
        self.p_entry = ttk.Entry(params, textvariable=self._p_var, width=5)
        self.p_entry.grid(row=0, column=1, padx=(0, 12))
        ttk.Label(params, text="Старт v:").grid(row=0, column=2, padx=(0, 4))
        self.v_entry = ttk.Entry(params, textvariable=self._v_var, width=5)
        self.v_entry.grid(row=0, column=3, padx=(0, 12))
        ttk.Label(params, text="Дисциплина T:").grid(row=0, column=4, padx=(0, 4))
        self.mode_box = ttk.Combobox(
            params,
            textvariable=self._mode_var,
            values=tuple(m.value for m in TraversalMode),
            state="readonly",
            width=28,
        )
        self.mode_box.grid(row=0, column=5, padx=(0, 12))
        self.directed_check = ttk.Checkbutton(params, text="Ориентированный граф", variable=self._directed_var)
        self.directed_check.grid(row=0, column=6)

        left = ttk.Frame(self)
        left.grid(row=1, column=0, sticky="nsew", padx=(0, 10), pady=8)
        left.columnconfigure(0, weight=1)
        ttk.Label(left, text="Список рёбер / дуг (по одному «u w» в строке):").grid(row=0, column=0, sticky="w")
        self.edges_input = tk.Text(left, width=30, height=8, font=("Consolas", 10))
        self.edges_input.grid(row=1, column=0, sticky="ew", pady=(4, 8))
        self.edges_input.insert("1.0", EXAMPLE_EDGES)

        buttons = ttk.Frame(left)
        buttons.grid(row=2, column=0, sticky="w", pady=(0, 8))
        self.start_button = ttk.Button(buttons, text="Начать")
        self.start_button.grid(row=0, column=0, padx=(0, 6))
        self.next_button = ttk.Button(buttons, text="Следующий шаг", state="disabled")
        self.next_button.grid(row=0, column=1, padx=(0, 6))
        self.auto_button = ttk.Button(buttons, text="До конца", state="disabled")
        self.auto_button.grid(row=0, column=2, padx=(0, 6))
        self.reset_button = ttk.Button(buttons, text="Сброс")
        self.reset_button.grid(row=0, column=3)

        info_frame = ttk.LabelFrame(left, text="Состояние модели", padding=8)
        info_frame.grid(row=3, column=0, sticky="ew")
        self.vertex_label = ttk.Label(info_frame)
        self.vertex_label.grid(row=0, column=0, sticky="w", pady=2)
        self.buffer_label = ttk.Label(info_frame)
        self.buffer_label.grid(row=1, column=0, sticky="w", pady=2)
        self.marks_label = ttk.Label(info_frame)
        self.marks_label.grid(row=2, column=0, sticky="w", pady=2)
        self.order_label = ttk.Label(info_frame, font=("TkDefaultFont", 9, "bold"))
        self.order_label.grid(row=3, column=0, sticky="w", pady=2)
        self.ticks_label = ttk.Label(info_frame)
        self.ticks_label.grid(row=4, column=0, sticky="w", pady=2)

        right = ttk.Frame(self)
        right.grid(row=1, column=1, sticky="nsew", pady=8)
        self.canvas = tk.Canvas(right, width=440, height=320, background="white", relief="solid", borderwidth=1)
        self.canvas.grid(row=0, column=0, sticky="nsew")

        self.status_label = ttk.Label(self, font=("TkDefaultFont", 10, "bold"))
        self.status_label.grid(row=2, column=0, columnspan=2, sticky="w", pady=(4, 0))
        self.reset()

    def reset(self) -> None:
        self.canvas.delete("all")
        self.vertex_label.configure(text="Текущая вершина u: —")
        self.buffer_label.configure(text="Структура T[l..r−1]: ∅  (l = 1, r = 1)")
        self.marks_label.configure(text="Массив меток x: —")
        self.order_label.configure(text="Порядок обхода: ()")
        self.render_ticks(TicksPresentation(0))
        self.render_status(StatusPresentation("Задайте граф, выберите режим обхода и нажмите «Начать»"))
        self.render_controls(ControlsPresentation(True, False, False))

    def read_start_input(self) -> StartInput:
        return parse_graph_input(
            self._p_var.get(),
            self._v_var.get(),
            self.edges_input.get("1.0", "end"),
            directed=self._directed_var.get(),
            mode=TraversalMode(self._mode_var.get()),
        )

    def render_controls(self, controls: ControlsPresentation) -> None:
        input_state = "normal" if controls.start_enabled else "disabled"
        self.start_button.configure(state="normal" if controls.start_enabled else "disabled")
        self.next_button.configure(state="normal" if controls.next_enabled else "disabled")
        self.auto_button.configure(state="normal" if controls.auto_enabled else "disabled")
        self.p_entry.configure(state=input_state)
        self.v_entry.configure(state=input_state)
        self.mode_box.configure(state="readonly" if controls.start_enabled else "disabled")
        self.directed_check.configure(state=input_state)
        self.edges_input.configure(
            state=input_state,
            background="white" if controls.start_enabled else "#f0f0f0",
        )

    def render_graph(self, snapshot: TraversalSnapshot) -> None:
        self.vertex_label.configure(text=f"Текущая вершина u: {snapshot.u}")
        self.order_label.configure(text=f"Порядок обхода: ({', '.join(str(x) for x in snapshot.order)})")
        self.canvas.delete("all")
        p = snapshot.p
        cx, cy, rad = 220, 150, 110
        pts = [
            (
                cx + rad * math.cos(2 * math.pi * idx / p - math.pi / 2),
                cy + rad * math.sin(2 * math.pi * idx / p - math.pi / 2),
            )
            for idx in range(p)
        ]
        for a, b in snapshot.edges:
            x1, y1 = pts[a - 1]
            x2, y2 = pts[b - 1]
            dx, dy = x2 - x1, y2 - y1
            dist = math.hypot(dx, dy)
            if dist < 1e-6:
                continue
            ux, uy = dx / dist, dy / dist
            self.canvas.create_line(
                x1 + ux * 19,
                y1 + uy * 19,
                x2 - ux * 19,
                y2 - uy * 19,
                fill="#666666",
                width=2,
                arrow=tk.LAST if snapshot.directed else tk.NONE,
            )

        in_buf = set(snapshot.buffer)
        in_ord = set(snapshot.order)
        for idx, (x, y) in enumerate(pts, 1):
            if idx == snapshot.u:
                fill = "#ffb74d"
            elif idx in in_buf:
                fill = "#a5d6a7"
            elif idx in in_ord:
                fill = "#90caf9"
            else:
                fill = "#eeeeee"
            self.canvas.create_oval(x - 19, y - 19, x + 19, y + 19, fill=fill, outline="#333", width=1.5)
            self.canvas.create_text(x, y, text=str(idx), font=("TkDefaultFont", 10, "bold"))

        self.canvas.create_text(
            220,
            304,
            text="Оранжевая — u; зелёная — в T; голубая — обойдена; серая — не посещена",
            fill="#555",
            font=("TkDefaultFont", 8),
        )

    def render_buffer(self, snapshot: TraversalSnapshot) -> None:
        buf_text = "(" + ", ".join(str(x) for x in snapshot.buffer) + ")" if snapshot.buffer else "∅"
        self.buffer_label.configure(
            text=f"Структура T[l..r−1]: {buf_text}  (l = {snapshot.l}, r = {snapshot.r})"
        )

    def render_marks(self, snapshot: TraversalSnapshot) -> None:
        marks_text = "(" + ", ".join(str(m) for m in snapshot.marks) + ")"
        self.marks_label.configure(text=f"Массив меток x[1..{snapshot.p}]: {marks_text}")

    def render_status(self, status: StatusPresentation) -> None:
        self.status_label.configure(text=status.text)

    def render_ticks(self, ticks: TicksPresentation) -> None:
        self.ticks_label.configure(text=f"Вычислительные тики: {ticks.ticks}")

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message)
