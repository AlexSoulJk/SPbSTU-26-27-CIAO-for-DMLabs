"""Tkinter Window алгоритма 1.8.4 без доступа к Runtime."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import (
    AlgorithmPhase,
    CalculationMode,
    ControlsPresentation,
    StatusPresentation,
    TopologicalDataPresentation,
    idle_controls,
)
from ..parsing import (
    DEFAULT_MATRIX_TEXT,
    DEFAULT_N,
    DEFAULT_ORDER_TEXT,
    parse_input,
)
from .theme import (
    FONT,
    INK,
    LINE,
    MONO,
    SURFACE,
    configure_app_style,
    make_card,
    set_button_state,
)
from .graph import TopologyGraph

_INITIAL_MODE = CalculationMode.STEP_BY_STEP
_INITIAL_DATA = TopologicalDataPresentation(
    n=DEFAULT_N,
    relation=(),
    initial_order=(),
    remaining=(),
    result=(),
    k=0,
    w=0,
    m=0,
    tick_count=0,
    phase=AlgorithmPhase.IDLE,
    mode=_INITIAL_MODE,
)
_INITIAL_CONTROLS = idle_controls()
_INITIAL_STATUS = StatusPresentation(
    "Введите частичный порядок R и перестановку L. "
    "Пошаговый режим выдаёт по одному элементу W за переход."
)


class TopologicalSortWindow(ttk.Frame, BaseWindow):
    """Отображает DTO View и принимает ввод матрицы, L и режима."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=(24, 16), style="App.TFrame")
        configure_app_style(self.winfo_toplevel())
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)
        self._build_header()
        self._build_input()
        self._build_data()
        self._build_actions()
        self._build_status()
        self._apply_initial_config()

    def _build_header(self) -> None:
        ttk.Label(
            self,
            text="Топологическая сортировка",
            style="Title.TLabel",
        ).grid(row=0, column=0, sticky="w")
        ttk.Label(
            self,
            text="CIAO · 1.8.4 · select m in U, поиск минимума по матрице R и выдача W",
            style="Subtitle.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(2, 10))

    def _build_input(self) -> None:
        card = make_card(self, padding=14)
        card.grid(row=2, column=0, sticky="ew")
        card.columnconfigure(1, weight=1)
        card.columnconfigure(3, weight=2)
        card.columnconfigure(5, weight=1)

        ttk.Label(card, text="n", style="Section.TLabel").grid(
            row=0,
            column=0,
            sticky="w",
        )
        self._n = tk.StringVar(master=self, value=str(DEFAULT_N))
        self.n_entry = ttk.Entry(
            card,
            textvariable=self._n,
            width=7,
            style="App.TEntry",
            font=(FONT, 11),
        )
        self.n_entry.grid(row=1, column=0, sticky="w", padx=(0, 14), pady=(5, 0))

        ttk.Label(card, text="L — перестановка 1..n", style="Section.TLabel").grid(
            row=0,
            column=1,
            columnspan=2,
            sticky="w",
        )
        self._order = tk.StringVar(master=self, value=DEFAULT_ORDER_TEXT)
        self.order_entry = ttk.Entry(
            card,
            textvariable=self._order,
            width=24,
            style="App.TEntry",
            font=(FONT, 11),
        )
        self.order_entry.grid(
            row=1,
            column=1,
            columnspan=2,
            sticky="ew",
            padx=(0, 14),
            pady=(5, 0),
        )

        ttk.Label(card, text="Режим", style="Section.TLabel").grid(
            row=0,
            column=3,
            sticky="w",
        )
        self._mode = tk.StringVar(master=self, value=_INITIAL_MODE.title)
        self.mode_box = ttk.Combobox(
            card,
            textvariable=self._mode,
            values=tuple(mode.title for mode in CalculationMode),
            state="readonly",
            width=17,
            style="App.TCombobox",
            font=(FONT, 10),
        )
        self.mode_box.grid(row=1, column=3, sticky="ew", pady=(5, 0))

        ttk.Label(card, text="R — матрица отношения", style="Section.TLabel").grid(
            row=2,
            column=0,
            columnspan=3,
            sticky="w",
            pady=(10, 0),
        )
        self.matrix_text = tk.Text(
            card,
            height=4,
            width=30,
            wrap="none",
            font=(MONO, 11),
            relief="flat",
            highlightthickness=1,
            highlightbackground=LINE,
            highlightcolor="#3157D5",
            background=SURFACE,
            foreground=INK,
            insertbackground=INK,
            padx=8,
            pady=5,
        )
        self.matrix_text.grid(
            row=3,
            column=0,
            columnspan=3,
            sticky="ew",
            pady=(4, 0),
        )
        self.matrix_text.insert("1.0", DEFAULT_MATRIX_TEXT)

        ttk.Label(
            card,
            text=(
                "R[x,y] = 1 ⇔ x ≺ y. Нужны рефлексивность (диагональ 1), "
                "антисимметричность и транзитивность.\n"
                "Допустимы строки «1 0 1 1» или «1011». Для визуализации n ≤ 10."
            ),
            style="CardMuted.TLabel",
            justify="left",
        ).grid(
            row=2,
            column=3,
            columnspan=3,
            sticky="nw",
            padx=(16, 0),
            pady=(10, 0),
        )

    def _build_data(self) -> None:
        card = make_card(self, padding=14)
        card.grid(row=3, column=0, sticky="nsew", pady=(10, 0))
        card.columnconfigure(0, weight=1)
        card.rowconfigure(1, weight=1)

        top = ttk.Frame(card, style="Card.TFrame")
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(0, weight=1)
        ttk.Label(top, text="Ход алгоритма", style="Section.TLabel").grid(
            row=0,
            column=0,
            sticky="w",
        )
        self._m_label = ttk.Label(top, text="", style="Value.TLabel")
        self._m_label.grid(row=0, column=1, sticky="e")

        graph_frame = ttk.Frame(card, style="Card.TFrame")
        graph_frame.grid(row=1, column=0, sticky="nsew", pady=(4, 0))
        graph_frame.columnconfigure(0, weight=1)
        graph_frame.rowconfigure(0, weight=1)
        self._graph = TopologyGraph(graph_frame, width=860, height=250)
        self._graph.grid(row=0, column=0, sticky="nsew")
        self._graph_scrollbar = ttk.Scrollbar(
            graph_frame,
            orient="vertical",
            command=self._graph.yview,
        )
        self._graph_scrollbar.grid(row=0, column=1, sticky="ns", padx=(5, 0))
        self._graph.configure(yscrollcommand=self._graph_scrollbar.set)
        self._graph.render(_INITIAL_DATA)

        bottom = ttk.Frame(card, style="Card.TFrame")
        bottom.grid(row=2, column=0, sticky="ew", pady=(4, 0))
        bottom.columnconfigure(0, weight=1)
        bottom.columnconfigure(1, weight=1)

        self._remaining_label = ttk.Label(
            bottom,
            text="",
            style="Card.TLabel",
            justify="left",
        )
        self._remaining_label.grid(row=0, column=0, sticky="w")
        self._result_label = ttk.Label(
            bottom,
            text="",
            style="Card.TLabel",
            justify="left",
        )
        self._result_label.grid(row=0, column=1, sticky="w", padx=(16, 0))
        self._counters_label = ttk.Label(
            bottom,
            text="",
            style="Counter.TLabel",
            justify="left",
        )
        self._counters_label.grid(
            row=1,
            column=0,
            columnspan=2,
            sticky="w",
            pady=(2, 0),
        )

    def _build_actions(self) -> None:
        actions = ttk.Frame(self, style="App.TFrame")
        actions.grid(row=4, column=0, sticky="w", pady=(10, 0))
        self.start_button = ttk.Button(
            actions,
            text="Запустить",
            style="App.TButton",
        )
        self.next_button = ttk.Button(
            actions,
            text="Следующий элемент",
            style="Secondary.TButton",
        )
        self.reset_button = ttk.Button(
            actions,
            text="Сбросить",
            style="Secondary.TButton",
        )
        self.finish_button = ttk.Button(
            actions,
            text="Завершить",
            style="Secondary.TButton",
        )
        for column, button in enumerate(
            (self.start_button, self.next_button, self.reset_button, self.finish_button)
        ):
            button.grid(row=0, column=column, padx=(0, 8))

    def _build_status(self) -> None:
        self._status = ttk.Label(
            self,
            text="",
            style="Status.TLabel",
            wraplength=920,
            justify="left",
        )
        self._status.grid(row=5, column=0, sticky="w", pady=(8, 0))

    def _apply_initial_config(self) -> None:
        self.render_data(_INITIAL_DATA)
        self.render_controls(_INITIAL_CONTROLS)
        self.render_status(_INITIAL_STATUS)

    def read_start_input(self):
        """Разбирает три поля и возвращает проверенный StartInput."""

        return parse_input(
            self._n.get(),
            self._order.get(),
            self.matrix_text.get("1.0", "end-1c"),
            mode=CalculationMode.from_title(self._mode.get()),
        )

    def render_data(self, presentation: TopologicalDataPresentation) -> None:
        self._graph.render(presentation)
        if presentation.initial_order:
            remaining = ", ".join(map(str, presentation.remaining)) or "∅"
            self._remaining_label.configure(
                text=(
                    f"L[1..k], k = {presentation.k}: ({remaining})\n"
                    f"L0 = ({', '.join(map(str, presentation.initial_order))})"
                )
            )
            issued = ", ".join(map(str, presentation.result)) or "∅"
            self._result_label.configure(
                text=(
                    f"W[1..w], w = {presentation.w}: ({issued})\n"
                    f"Выданные элементы не возвращаются в L."
                )
            )
            self._m_label.configure(
                text=f"m = {presentation.m}" if presentation.w else "m = —"
            )
            self._counters_label.configure(
                text=(
                    f"tick Controller: {presentation.tick_count}   ·   "
                    f"n = {presentation.n}   ·   n² + 3n + 1 = "
                    f"{presentation.n * presentation.n + 3 * presentation.n + 1}"
                )
            )
        else:
            self._remaining_label.configure(
                text="L[1..k]: —   ·   L0: —"
            )
            self._result_label.configure(text="W[1..w]: —")
            self._m_label.configure(text="m = —")
            self._counters_label.configure(text="tick Controller: 0")

    def render_controls(self, presentation: ControlsPresentation) -> None:
        set_button_state(
            self.start_button,
            visible=presentation.show_start,
            enabled=presentation.show_start,
        )
        set_button_state(
            self.next_button,
            visible=presentation.show_next,
            enabled=presentation.next_enabled,
        )
        set_button_state(
            self.reset_button,
            visible=presentation.show_reset,
            enabled=presentation.show_reset,
        )
        set_button_state(
            self.finish_button,
            visible=presentation.show_finish,
            enabled=presentation.show_finish,
        )
        entry_state = "normal" if presentation.input_enabled else "disabled"
        self.n_entry.configure(state=entry_state)
        self.order_entry.configure(state=entry_state)
        self.matrix_text.configure(state=entry_state)
        self.mode_box.configure(
            state="readonly" if presentation.mode_enabled else "disabled"
        )

    def render_status(self, presentation: StatusPresentation) -> None:
        self._status.configure(text=presentation.text)

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message, parent=self)


__all__ = ["TopologicalSortWindow"]
