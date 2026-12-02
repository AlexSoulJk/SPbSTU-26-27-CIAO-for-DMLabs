"""Tkinter-отрисовка BFS/DFS; Runtime и контексты CIAO недоступны окну."""
from __future__ import annotations
import math
import tkinter as tk
from tkinter import ttk, messagebox
from ciao.visualization.ui import BaseWindow, UIErrorInfo
from ..contracts import (
    RunMode, StartInput, TraversalKind, TraversalPresentation, parse_edges,
)
from ..model import Graph


class TraversalWindow(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self._mode = tk.StringVar(value=RunMode.STEP.value)
        self._kind = tk.StringVar(value=TraversalKind.BFS.value)
        self._frame_ms = tk.IntVar(value=400)
        self._running_mode = RunMode.STEP
        self._last: TraversalPresentation | None = None
        self._build()

    def _build(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        ttk.Label(self, text="Обходы графов: BFS / DFS", font=("TkDefaultFont", 19, "bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 9))
        top = ttk.LabelFrame(self, text="Входные данные и режим CIAO", padding=9)
        top.grid(row=1, column=0, sticky="ew")
        left = ttk.Frame(top)
        left.pack(side="left", padx=(0, 12))
        ttk.Label(left, text="Число вершин (1–30)").pack(anchor="w")
        self.vertices = ttk.Entry(left, width=8)
        self.vertices.insert(0, "4")
        self.vertices.pack(anchor="w", pady=(0, 5))
        ttk.Label(left, text="Начальная вершина").pack(anchor="w")
        self.start_vertex = ttk.Entry(left, width=8)
        self.start_vertex.insert(0, "1")
        self.start_vertex.pack(anchor="w")
        ed = ttk.Frame(top)
        ed.pack(side="left", padx=(0, 12))
        ttk.Label(ed, text="Рёбра — два номера в строке").pack(anchor="w")
        self.edges_input = tk.Text(ed, width=25, height=6, font=("TkFixedFont", 11))
        self.edges_input.insert("1.0", "1 2\n1 4\n2 3\n2 4\n3 4")
        self.edges_input.pack()
        opts = ttk.Frame(top)
        opts.pack(side="left", padx=(0, 12))
        for kind in TraversalKind:
            ttk.Radiobutton(opts, text=kind.value, variable=self._kind, value=kind.value).pack(anchor="w")
        for mode, caption in ((RunMode.STEP, "Пошагово"), (RunMode.AUTOMATIC, "Автоматически")):
            ttk.Radiobutton(opts, text=caption, variable=self._mode, value=mode.value).pack(anchor="w")
        controls = ttk.Frame(top)
        controls.pack(side="left", fill="x", expand=True)
        self.start_button = ttk.Button(controls, text="Применить / построить")
        self.start_button.pack(fill="x", pady=(0, 5))
        self.next_button = ttk.Button(controls, text="Шаг ▶")
        self.next_button.pack(fill="x")
        self.next_button.state(["disabled"])
        ttk.Label(controls, text="Задержка автопоказа, мс").pack(anchor="w", pady=(9, 0))
        tk.Scale(controls, from_=80, to=1000, resolution=20, orient="horizontal",
                 variable=self._frame_ms, length=200).pack(fill="x")
        mid = ttk.Frame(self)
        mid.grid(row=2, column=0, sticky="nsew", pady=9)
        mid.columnconfigure(0, weight=3)
        mid.columnconfigure(1, weight=2)
        mid.rowconfigure(0, weight=1)
        graph_box = ttk.LabelFrame(mid, text="Граф и состояние обхода", padding=5)
        graph_box.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.canvas = tk.Canvas(graph_box, bg="white", highlightthickness=0, height=340)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda _e: self._draw())
        data = ttk.LabelFrame(mid, text="Модель, стек / очередь", padding=8)
        data.grid(row=0, column=1, sticky="nsew")
        self.metrics = ttk.Label(data, text="Ожидается запуск", justify="left")
        self.metrics.pack(anchor="w", pady=(0, 9))
        self.frontier = ttk.Label(data, text="T: —", wraplength=320, justify="left")
        self.frontier.pack(anchor="w", pady=(0, 6))
        self.marks = ttk.Label(data, text="x: —", wraplength=320, justify="left")
        self.marks.pack(anchor="w", pady=(0, 6))
        self.order = ttk.Label(data, text="Обход: —", wraplength=320, justify="left",
                               font=("TkDefaultFont", 11, "bold"))
        self.order.pack(anchor="w", pady=(0, 8))
        ttk.Label(data, text="Серый — не посещена\nСиний — в T\nОранжевый — текущая\nЗелёный — обработана", justify="left").pack(anchor="w")
        self.status = ttk.Label(self, text="Controller и View управляются CIAO Runtime")
        self.status.grid(row=3, column=0, sticky="ew")

    def read_start_input(self) -> StartInput:
        try:
            p = int(self.vertices.get())
            start = int(self.start_vertex.get())
        except ValueError as exc:
            raise ValueError("Количество вершин и начальная вершина должны быть целыми") from exc
        req = StartInput(p, parse_edges(self.edges_input.get("1.0", "end")),
                         start, TraversalKind(self._kind.get()), RunMode(self._mode.get()))
        Graph.from_edges(req.vertices, req.edges)
        if not 1 <= req.start_vertex <= p:
            raise ValueError("Начальная вершина должна быть от 1 до p")
        self._running_mode = req.mode
        self.start_button.configure(text="Применить / построить")
        self.start_button.state(["disabled"])
        self.next_button.state(["disabled"])
        self._last = None
        self.canvas.delete("all")
        return req

    def frame_delay_ms(self) -> int:
        return self._frame_ms.get() if self._running_mode is RunMode.AUTOMATIC else 0

    def render_data(self, presentation: TraversalPresentation) -> None:
        self._last = presentation
        s = presentation.snapshot
        self.metrics.configure(text=(f"Алгоритм: {s.kind.value}    p={s.vertices}  q={len(s.edges)}\n"
                                     f"Controller tick: {s.controller_ticks}\n"
                                     f"View tick: {presentation.view_ticks}\n"
                                     f"l={s.l}, r={s.r}, i={s.i}, k={s.k if s.k is not None else '—'}"))
        self.frontier.configure(text="T: " + (", ".join(map(str, s.frontier)) or "∅"))
        self.marks.configure(text="x: " + ", ".join(f"{i}:{v if v is not None else '—'}"
                                                       for i, v in enumerate(s.marks, 1)))
        self.order.configure(text="Порядок обхода: " + (" → ".join(map(str, s.order)) or "∅"))
        self.status.configure(text=(
            f"Обход {s.kind.value} завершён. Можно запустить новый обход."
            if s.finished else s.message
        ))
        self._draw()
        self.start_button.state(["disabled"])
        self.next_button.state(["disabled"])

    def _draw(self) -> None:
        if self._last is None:
            return
        s = self._last.snapshot
        c = self.canvas
        c.delete("all")
        w, h = max(120, c.winfo_width()), max(120, c.winfo_height())
        rad = max(13, min(25, int(min(w, h) / (max(8, s.vertices) * 0.9))))
        rx, ry = max(40, w * 0.39), max(35, h * 0.38)
        coords = {v: (w/2 + rx * math.cos(-math.pi/2 + 2*math.pi*(v-1)/s.vertices),
                      h/2 + ry * math.sin(-math.pi/2 + 2*math.pi*(v-1)/s.vertices))
                  for v in range(1, s.vertices+1)}
        for a, b in s.edges:
            c.create_line(*coords[a], *coords[b], fill="#a0aec0", width=2)
        for v, (x, y) in coords.items():
            color = ("#16a34a" if v in s.processed else "#f59e0b" if v == s.current
                     else "#2563eb" if v in s.frontier else "#e2e8f0")
            c.create_oval(x-rad, y-rad, x+rad, y+rad, fill=color,
                          outline="#94a3b8" if color=="#e2e8f0" else color)
            c.create_text(x, y, text=str(v), fill="#172338" if color=="#e2e8f0" else "white",
                          font=("TkDefaultFont", max(10, int(rad*.65)), "bold"))

    def allow_restart(self) -> None:
        self.start_button.configure(text="Запустить заново")
        self.start_button.state(["!disabled"])

    def allow_step(self) -> None:
        self.next_button.state(["!disabled"])

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message, parent=self)
