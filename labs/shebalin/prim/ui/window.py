"""Tkinter-окно получает снимки от View и не обращается к Runtime."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import PrimSnapshot, StartInput, format_weight
from ..parsing import EXAMPLE_MATRIX, parse_input
from .graph import EDGE, NAVY, SOFT_TEAL, TEAL, GraphCanvas


_BACKGROUND = "#F3F6FA"
_TEXT = "#20354A"
_SECONDARY = "#4E6174"
_ERROR = "#92211E"
_AUTOPLAY_MS = 650


class PrimWindow(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        style = ttk.Style(master)
        style.configure("Prim.TFrame", background=_BACKGROUND)
        style.configure("Prim.TLabel", background=_BACKGROUND, foreground=_TEXT)
        style.configure("Prim.Note.TLabel", background=_BACKGROUND, foreground=_SECONDARY)
        super().__init__(master, padding=17, style="Prim.TFrame")
        self._auto = False
        self._timer: str | None = None
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)
        self._build_header()
        self._build_inputs()
        self._build_graph()
        self.show_example()

    def _build_header(self) -> None:
        header = ttk.Frame(self, style="Prim.TFrame")
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 14))
        ttk.Label(header, text="Алгоритм Прима", style="Prim.TLabel",
                  font=("TkDefaultFont", 20, "bold")).pack(anchor="w")
        ttk.Label(header, text="Минимальное остовное дерево взвешенного графа",
                  style="Prim.Note.TLabel").pack(anchor="w", pady=(2, 0))

    def _build_inputs(self) -> None:
        left = ttk.LabelFrame(self, text="Входные данные", padding=12)
        left.grid(row=1, column=0, sticky="ns", padx=(0, 14))
        left.columnconfigure(0, weight=1)
        ttk.Label(left, text="Матрица весов C", font=("TkDefaultFont", 10, "bold")).grid(row=0, column=0, sticky="w")
        ttk.Label(left, width=33, wraplength=265, justify="left",
                  text="Одна вершина на строку. Разделяйте веса пробелами. ∞, inf или — обозначают отсутствие ребра.").grid(
                      row=1, column=0, sticky="ew", pady=(3, 8))
        editor = ttk.Frame(left)
        editor.grid(row=2, column=0, sticky="nsew")
        editor.columnconfigure(0, weight=1)
        self.matrix_text = tk.Text(editor, height=8, width=28, font="TkFixedFont", wrap="none",
                                   relief="solid", borderwidth=1, padx=7, pady=5,
                                   foreground=_TEXT, insertbackground=NAVY, undo=True, takefocus=True)
        self.matrix_text.grid(row=0, column=0, sticky="nsew")
        vertical_scrollbar = ttk.Scrollbar(editor, orient="vertical", command=self.matrix_text.yview)
        horizontal_scrollbar = ttk.Scrollbar(editor, orient="horizontal", command=self.matrix_text.xview)
        vertical_scrollbar.grid(row=0, column=1, sticky="ns")
        horizontal_scrollbar.grid(row=1, column=0, sticky="ew")
        self.matrix_text.configure(yscrollcommand=vertical_scrollbar.set, xscrollcommand=horizontal_scrollbar.set)
        self.matrix_text.bind("<Tab>", self._focus_next)
        self.matrix_text.bind("<Shift-Tab>", self._focus_previous)
        self.matrix_text.bind("<Control-a>", self._select_matrix)

        start = ttk.Frame(left)
        start.grid(row=3, column=0, sticky="ew", pady=(13, 9))
        ttk.Label(start, text="Начальная вершина").pack(side="left", padx=(0, 10))
        self.start_vertex = tk.StringVar(value="1")
        self.vertex_entry = ttk.Entry(start, textvariable=self.start_vertex, width=6)
        self.vertex_entry.pack(side="left")

        buttons = ttk.Frame(left)
        buttons.grid(row=4, column=0, sticky="ew")
        for column in range(2):
            buttons.columnconfigure(column, weight=1)
        self.start_button = ttk.Button(buttons, text="Начать")
        self.advance_button = ttk.Button(buttons, text="Шаг")
        self.auto_button = ttk.Button(buttons, text="Авто", command=self.toggle_auto)
        self.reset_button = ttk.Button(buttons, text="Сброс")
        self.example_button = ttk.Button(left, text="Матрица из отчёта", command=self.show_example)
        for index, button in enumerate((self.start_button, self.advance_button, self.auto_button, self.reset_button)):
            button.grid(row=index // 2, column=index % 2, sticky="ew", padx=2, pady=2)
        self.example_button.grid(row=5, column=0, sticky="ew", pady=(8, 0))

        self._status = ttk.Label(left, width=33, wraplength=265, justify="left")
        self._status.grid(row=6, column=0, sticky="ew", pady=(17, 0))

    def _build_graph(self) -> None:
        right = ttk.Frame(self, style="Prim.TFrame")
        right.grid(row=1, column=1, sticky="nsew")
        right.rowconfigure(0, weight=1)
        right.columnconfigure(0, weight=1)

        chart = ttk.LabelFrame(right, text="Граф и текущий остов", padding=8)
        chart.grid(row=0, column=0, sticky="nsew")
        chart.rowconfigure(0, weight=1)
        chart.columnconfigure(0, weight=1)
        self.graph = GraphCanvas(chart)
        self.graph.grid(row=0, column=0, sticky="nsew")
        legend = ttk.Frame(chart)
        legend.grid(row=1, column=0, sticky="w", pady=(6, 0))
        for color, label in ((EDGE, "Ребро графа"), (TEAL, "В остове"), (NAVY, "Добавлено на шаге")):
            swatch = tk.Canvas(legend, width=23, height=12, highlightthickness=0,
                               background=ttk.Style(self).lookup("TFrame", "background"))
            swatch.create_line(1, 6, 22, 6, fill=color, width=3)
            swatch.pack(side="left")
            ttk.Label(legend, text=label).pack(side="left", padx=(4, 14))

        labels = ttk.LabelFrame(right, text="Метки вершин", padding=8)
        labels.grid(row=1, column=0, sticky="ew", pady=(12, 0))
        labels.columnconfigure(0, weight=1)
        columns = ("vertex", "alpha", "beta", "state")
        self.labels = ttk.Treeview(labels, columns=columns, show="headings", height=5, selectmode="browse")
        for name, heading, width in zip(columns, ("Вершина", "α · сосед в S", "β · вес ребра", "Состояние"),
                                        (82, 113, 115, 145)):
            self.labels.heading(name, text=heading)
            self.labels.column(name, anchor="center", width=width, minwidth=65)
        self.labels.tag_configure("included", background=SOFT_TEAL, foreground=NAVY)
        self.labels.grid(row=0, column=0, sticky="ew")
        scroll = ttk.Scrollbar(labels, command=self.labels.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.labels.configure(yscrollcommand=scroll.set)

        self._summary = ttk.Label(labels, text="Остов ещё не построен", font=("TkDefaultFont", 10, "bold"))
        self._summary.grid(row=1, column=0, columnspan=2, sticky="w", pady=(8, 0))

    def read_start_input(self) -> StartInput:
        return parse_input(self.matrix_text.get("1.0", "end-1c"), self.start_vertex.get())

    def show_example(self) -> None:
        self.matrix_text.delete("1.0", "end")
        self.matrix_text.insert("1.0", EXAMPLE_MATRIX)
        self.start_vertex.set("1")
        self.clear_display()
        self.graph.show(self.read_start_input().matrix)

    def show_busy(self) -> None:
        self._cancel_timer()
        self._set_editable(False)
        self._set_enabled(self.advance_button, False)
        self._set_enabled(self.auto_button, self._auto)
        self._set_enabled(self.reset_button, False)
        self._status.configure(text="Вычисляется следующий кадр…", foreground=_TEXT)

    def render_graph(self, snapshot: PrimSnapshot) -> None:
        self.graph.show(snapshot.request.matrix, snapshot)

    def render_labels(self, snapshot: PrimSnapshot) -> None:
        self.labels.delete(*self.labels.get_children())
        for vertex, (alpha, beta) in enumerate(zip(snapshot.alpha, snapshot.beta), 1):
            if vertex in snapshot.vertices:
                values, tags = (vertex, "—", "—", "В остове"), ("included",)
            else:
                values, tags = (vertex, alpha, format_weight(beta), "Вне остова"), ()
            self.labels.insert("", "end", values=values, tags=tags)

        size = len(snapshot.request.matrix)
        if snapshot.finished:
            description = "Минимальный остов построен."
            self._stop_auto()
        elif snapshot.edges:
            u, v = snapshot.edges[-1]
            weight = format_weight(snapshot.request.matrix[u - 1][v - 1])
            description = f"Добавлено ребро {u}–{v} веса {weight}."
        else:
            description = f"Выбрана вершина {snapshot.request.start_vertex}. Метки инициализированы."
        self._status.configure(text=f"Шаг {snapshot.step} из {size - 1}\n{description}", foreground=_TEXT)
        self._summary.configure(text=f"Рёбер в остове: {len(snapshot.edges)} из {size - 1}   ·   Суммарный вес: {format_weight(snapshot.total)}")
        self._set_enabled(self.advance_button, not snapshot.finished)
        self._set_enabled(self.auto_button, not snapshot.finished)
        self._set_enabled(self.reset_button, True)
        self._schedule_auto()

    def clear_display(self) -> None:
        self._stop_auto()
        self.graph.show(())
        self.labels.delete(*self.labels.get_children())
        self._summary.configure(text="Остов ещё не построен")
        self._status.configure(text="Проверьте матрицу и нажмите «Начать».", foreground=_TEXT)
        self._set_editable(True)
        for button in (self.advance_button, self.auto_button, self.reset_button):
            self._set_enabled(button, False)

    def toggle_auto(self) -> None:
        if self._auto:
            self._stop_auto()
            if self.advance_button.instate(["disabled"]):
                self._set_enabled(self.auto_button, False)
        else:
            self._auto = True
            self.auto_button.configure(text="Пауза")
            self._schedule_auto()

    def _schedule_auto(self) -> None:
        if self._auto and self._timer is None:
            self._timer = self.after(_AUTOPLAY_MS, self._advance_automatically)

    def _advance_automatically(self) -> None:
        self._timer = None
        if self._auto:
            self.advance_button.invoke()

    def _cancel_timer(self) -> None:
        if self._timer is not None:
            self.after_cancel(self._timer)
            self._timer = None

    def _stop_auto(self) -> None:
        self._auto = False
        self._cancel_timer()
        self.auto_button.configure(text="Авто")

    def show_error(self, error: UIErrorInfo) -> None:
        self._stop_auto()
        self._status.configure(text=error.message, foreground=_ERROR)

    def _set_editable(self, enabled: bool) -> None:
        self.matrix_text.configure(state="normal" if enabled else "disabled")
        self._set_enabled(self.vertex_entry, enabled)
        self._set_enabled(self.start_button, enabled)
        self._set_enabled(self.example_button, enabled)

    @staticmethod
    def _set_enabled(widget: ttk.Widget, enabled: bool) -> None:
        widget.state(["!disabled" if enabled else "disabled"])

    def _focus_next(self, event: tk.Event) -> str:
        self.matrix_text.tk_focusNext().focus_set()
        return "break"

    def _focus_previous(self, event: tk.Event) -> str:
        self.matrix_text.tk_focusPrev().focus_set()
        return "break"

    def _select_matrix(self, event: tk.Event) -> str:
        self.matrix_text.tag_add("sel", "1.0", "end-1c")
        return "break"
