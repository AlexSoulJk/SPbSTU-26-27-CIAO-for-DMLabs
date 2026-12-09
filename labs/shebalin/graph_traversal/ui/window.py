"""Редактор графа, отображение кадров и управление воспроизведением."""

from __future__ import annotations

from math import cos, pi, sin
import tkinter as tk
from tkinter import ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import ControlsPresentation, GraphSnapshot, StartInput, TraversalMode


EXAMPLE_EDGES = "1 2\n1 4\n2 3\n2 4\n3 4"
AUTO_INTERVAL_MS = 720
CANVAS_INK = "#172b4d"
CANVAS_OUTLINE = "#d2dce8"
ACTIVE = "#174ea6"
QUEUED = "#f6c875"
VISITED = "#bbddd0"
UNSEEN = "#edf1f7"


def parse_input(vertex_count: str, source: str, raw_edges: str, mode: str) -> StartInput:
    try:
        count, start = int(vertex_count), int(source)
    except ValueError:
        raise ValueError("Число вершин и начальная вершина должны быть целыми.") from None
    if not 1 <= count <= 30:
        raise ValueError("Число вершин в редакторе должно быть от 1 до 30.")
    edges = set()
    for line_number, raw_line in enumerate(raw_edges.splitlines(), 1):
        if not raw_line.strip():
            continue
        try:
            u, v = map(int, raw_line.split())
        except ValueError:
            raise ValueError(f"Строка {line_number}: укажи два целых номера через пробел.") from None
        if not 1 <= u <= count or not 1 <= v <= count or u == v:
            raise ValueError(f"Строка {line_number}: нужны разные номера от 1 до {count}.")
        edges.add((min(u, v), max(u, v)))
    return StartInput(count, tuple(sorted(edges)), start, TraversalMode(mode))


class TraversalWindow(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=18)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)
        self._preview: StartInput | None = None
        self._snapshot: GraphSnapshot | None = None
        self._auto = False
        self._auto_job: str | None = None
        self._step_enabled = False
        self._count = tk.StringVar(self, value="4")
        self._source = tk.StringVar(self, value="1")
        self._mode = tk.StringVar(self, value=TraversalMode.BFS.value)
        self.status = tk.StringVar(self)
        self.frontier_title = tk.StringVar(self)
        self.frontier_value = tk.StringVar(self)
        self.mark_values = tk.StringVar(self)
        self.order_values = tk.StringVar(self)

        ttk.Label(self, text="Обход графа", font=("TkDefaultFont", 20, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 13),
        )
        self._build_editor()
        self._build_display()
        self.clear()
        self.render_controls(ControlsPresentation(True, False, True))

    def _build_editor(self) -> None:
        sidebar = ttk.LabelFrame(self, text="Входные данные", padding=12)
        sidebar.grid(row=1, column=0, sticky="ns", padx=(0, 14))
        sidebar.columnconfigure(0, weight=1)
        sidebar.columnconfigure(1, weight=1)
        sidebar.rowconfigure(7, weight=1)

        ttk.Label(sidebar, text="Число вершин").grid(row=0, column=0, sticky="w")
        self.count_entry = ttk.Entry(sidebar, textvariable=self._count, width=8)
        self.count_entry.grid(row=0, column=1, sticky="e")
        ttk.Label(sidebar, text="Начальная вершина").grid(row=1, column=0, sticky="w", pady=7)
        self.source_entry = ttk.Entry(sidebar, textvariable=self._source, width=8)
        self.source_entry.grid(row=1, column=1, sticky="e", pady=7)
        ttk.Label(sidebar, text="Способ обхода").grid(row=2, column=0, columnspan=2, sticky="w", pady=(4, 3))
        self.bfs_option = ttk.Radiobutton(sidebar, text="В ширину (BFS)", variable=self._mode, value="BFS")
        self.dfs_option = ttk.Radiobutton(sidebar, text="В глубину (DFS)", variable=self._mode, value="DFS")
        self.bfs_option.grid(row=3, column=0, columnspan=2, sticky="w")
        self.dfs_option.grid(row=4, column=0, columnspan=2, sticky="w", pady=(2, 10))
        ttk.Label(sidebar, text="Рёбра неориентированного графа").grid(row=5, column=0, columnspan=2, sticky="w")
        ttk.Label(sidebar, text="По одному ребру на строку, например 1 4.").grid(
            row=6, column=0, columnspan=2, sticky="w", pady=(3, 5),
        )
        edge_panel = ttk.Frame(sidebar)
        edge_panel.grid(row=7, column=0, columnspan=2, sticky="nsew")
        edge_panel.columnconfigure(0, weight=1)
        edge_panel.rowconfigure(0, weight=1)
        self.edges = tk.Text(edge_panel, height=8, width=22, padx=8, pady=6, wrap="none", font="TkFixedFont")
        scrollbar = ttk.Scrollbar(edge_panel, orient="vertical", command=self.edges.yview)
        self.edges.configure(yscrollcommand=scrollbar.set)
        self.edges.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.edges.insert("1.0", EXAMPLE_EDGES)

        self.start_button = ttk.Button(sidebar, text="Начать")
        self.step_button = ttk.Button(sidebar, text="Следующая вершина")
        self.auto_button = ttk.Button(sidebar, text="Авто", command=self.toggle_auto)
        self.reset_button = ttk.Button(sidebar, text="Сброс")
        self.start_button.grid(row=8, column=0, columnspan=2, sticky="ew", pady=(13, 5))
        self.step_button.grid(row=9, column=0, columnspan=2, sticky="ew", pady=(0, 5))
        self.auto_button.grid(row=10, column=0, sticky="ew", padx=(0, 4))
        self.reset_button.grid(row=10, column=1, sticky="ew", padx=(4, 0))

    def _build_display(self) -> None:
        display = ttk.Frame(self)
        display.grid(row=1, column=1, sticky="nsew")
        display.columnconfigure(0, weight=1)
        display.rowconfigure(1, weight=1)
        ttk.Label(display, textvariable=self.status, wraplength=560).grid(row=0, column=0, sticky="w")

        self.canvas = tk.Canvas(
            display, width=480, height=290, bg="white", highlightbackground=CANVAS_OUTLINE, highlightthickness=1,
        )
        self.canvas.grid(row=1, column=0, sticky="nsew", pady=(9, 6))
        self.canvas.bind("<Configure>", self._redraw)

        legend = ttk.Frame(display)
        legend.grid(row=2, column=0, sticky="w", pady=(0, 9))
        for column, (color, name) in enumerate((
            (ACTIVE, "Текущая"), (QUEUED, "В очереди / стеке"),
            (VISITED, "Обойдена"), (UNSEEN, "Не обнаружена"),
        )):
            item = ttk.Frame(legend)
            item.grid(row=0, column=column, padx=(0, 11))
            swatch = tk.Canvas(item, width=12, height=12, highlightthickness=0)
            swatch.pack(side="left", padx=(0, 4))
            swatch.create_oval(1, 1, 11, 11, fill=color, outline=CANVAS_OUTLINE)
            ttk.Label(item, text=name).pack(side="left")

        info = ttk.LabelFrame(display, text="Состояние обхода", padding=8)
        info.grid(row=3, column=0, sticky="ew")
        info.columnconfigure(1, weight=1)
        ttk.Label(info, textvariable=self.frontier_title, font=("TkDefaultFont", 10, "bold")).grid(
            row=0, column=0, sticky="nw", padx=(0, 10),
        )
        ttk.Label(info, text="Порядок", font=("TkDefaultFont", 10, "bold")).grid(
            row=1, column=0, sticky="nw", padx=(0, 10), pady=(4, 0),
        )
        ttk.Label(info, text="Обнаружены", font=("TkDefaultFont", 10, "bold")).grid(
            row=2, column=0, sticky="nw", padx=(0, 10), pady=(4, 0),
        )
        for row, variable in enumerate((self.frontier_value, self.order_values, self.mark_values)):
            ttk.Label(info, textvariable=variable, wraplength=430).grid(row=row, column=1, sticky="w", pady=(4, 0))

    def read_start_input(self) -> StartInput:
        return parse_input(self._count.get(), self._source.get(), self.edges.get("1.0", "end"), self._mode.get())

    def render_controls(self, controls: ControlsPresentation) -> None:
        self._step_enabled = controls.step_enabled
        input_state = "normal" if controls.start_enabled else "disabled"
        for widget in (self.count_entry, self.source_entry, self.edges, self.bfs_option, self.dfs_option, self.start_button):
            widget.configure(state=input_state)
        self.step_button.configure(state="normal" if self._step_enabled else "disabled")
        self.reset_button.configure(state="normal" if controls.reset_enabled else "disabled")
        self.auto_button.configure(state="normal" if self._step_enabled or self._auto else "disabled")
        self._schedule_auto()

    def render_graph(self, snapshot: GraphSnapshot) -> None:
        self._snapshot = snapshot
        self._redraw()
        if snapshot.finished:
            self.stop_auto()
            visited = len(snapshot.order)
            missing = snapshot.request.vertex_count - visited
            extra = f" · вне начальной компоненты: {missing}" if missing else ""
            self.status.set(f"Готово · обойдено вершин: {visited}{extra}")
        else:
            self.status.set(f"{snapshot.request.mode.value} · шаг {len(snapshot.order)} · вершина {snapshot.current}")

    def render_frontier(self, snapshot: GraphSnapshot) -> None:
        is_bfs = snapshot.request.mode is TraversalMode.BFS
        self.frontier_title.set("Очередь" if is_bfs else "Стек")
        if snapshot.frontier:
            order = ", ".join(map(str, snapshot.frontier))
            next_vertex = snapshot.frontier[0] if is_bfs else snapshot.frontier[-1]
            self.frontier_value.set(f"{order}  ·  следующий: {next_vertex}")
        else:
            self.frontier_value.set("Пусто")

    def render_marks(self, snapshot: GraphSnapshot) -> None:
        self.order_values.set(" → ".join(map(str, snapshot.order)))
        self.mark_values.set(", ".join(str(v) for v, marked in enumerate(snapshot.marks, 1) if marked) or "—")

    def _redraw(self, _event: tk.Event | None = None) -> None:
        self.canvas.delete("all")
        snapshot = self._snapshot
        graph = snapshot.request if snapshot else self._preview
        if graph is None:
            return

        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()
        center_x, center_y = width / 2, height / 2
        radius = max(0, min(width, height) / 2 - 35)
        node_radius = max(10, min(20, radius * pi / graph.vertex_count - 3))
        points = {}
        for vertex in range(1, graph.vertex_count + 1):
            theta = 2 * pi * (vertex - 1) / graph.vertex_count - pi / 2
            distance = radius if graph.vertex_count > 1 else 0
            points[vertex] = (center_x + distance * cos(theta), center_y + distance * sin(theta))

        tree_edges = {tuple(sorted(edge)) for edge in snapshot.tree_edges} if snapshot else set()
        graph_edges = set(graph.edges)
        for edges, color, weight in ((graph_edges - tree_edges, CANVAS_OUTLINE, 2), (tree_edges, "#438d78", 3)):
            for u, v in edges:
                self.canvas.create_line(*points[u], *points[v], fill=color, width=weight)

        frontier = set(snapshot.frontier) if snapshot else set()
        visited = set(snapshot.order) if snapshot else set()
        current = snapshot.current if snapshot else None
        for vertex, (x, y) in points.items():
            color = UNSEEN
            if vertex == current:
                color = ACTIVE
            elif vertex in frontier:
                color = QUEUED
            elif vertex in visited:
                color = VISITED
            self.canvas.create_oval(
                x - node_radius, y - node_radius, x + node_radius, y + node_radius,
                fill=color, outline=CANVAS_INK, width=1,
            )
            self.canvas.create_text(
                x, y, text=str(vertex), fill="white" if vertex == current else CANVAS_INK,
                font=("TkDefaultFont", max(8, round(node_radius * 0.6)), "bold"),
            )

    def toggle_auto(self) -> None:
        if self._auto:
            self.stop_auto()
        elif self._step_enabled:
            self._auto = True
            self.auto_button.configure(text="Пауза")
            self._schedule_auto()

    def stop_auto(self) -> None:
        self._auto = False
        self._cancel_auto_job()
        self.auto_button.configure(text="Авто", state="normal" if self._step_enabled else "disabled")

    def _cancel_auto_job(self) -> None:
        if self._auto_job is not None:
            self.after_cancel(self._auto_job)
            self._auto_job = None

    def _schedule_auto(self) -> None:
        self._cancel_auto_job()
        if self._auto and self._step_enabled:
            self._auto_job = self.after(AUTO_INTERVAL_MS, self._play_step)

    def _play_step(self) -> None:
        self._auto_job = None
        if self._auto and self._step_enabled:
            self.step_button.invoke()

    def clear(self) -> None:
        self.stop_auto()
        self._snapshot = None
        self._preview = None
        try:
            self._preview = self.read_start_input()
        except ValueError:
            pass
        self._redraw()
        self.status.set("Введи граф, выбери способ обхода и нажми «Начать».")
        self.frontier_title.set("Очередь / стек")
        self.frontier_value.set("—")
        self.order_values.set("—")
        self.mark_values.set("—")

    def show_error(self, error: UIErrorInfo) -> None:
        self.stop_auto()
        self.status.set(error.message)
