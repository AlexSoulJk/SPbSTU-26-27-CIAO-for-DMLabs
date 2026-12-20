"""Tkinter Window алгоритма 3.5.1 без доступа к Runtime."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import (
    AlgorithmPhase,
    CalculationMode,
    ControlsPresentation,
    StartInput,
    StatusPresentation,
    TupleDataPresentation,
    idle_controls,
    parse_bits,
)
from .theme import (
    FONT,
    BitStrip,
    configure_app_style,
    make_card,
    set_button_state,
)

INITIAL_BITS = (1, 0, 1, 1)

_INITIAL_MODE = CalculationMode.STEP_BY_STEP
_INITIAL_DATA = TupleDataPresentation(
    bits=INITIAL_BITS,
    processed=0,
    value=0,
    previous_value=None,
    current_bit=None,
    tick_count=0,
    phase=AlgorithmPhase.IDLE,
    mode=_INITIAL_MODE,
)
_INITIAL_CONTROLS = idle_controls()
_INITIAL_STATUS = StatusPresentation(
    "Введите кортеж и нажмите «Запустить». Первый бит — старший разряд."
)


class TupleNumberWindow(ttk.Frame, BaseWindow):
    """Отображает DTO View и предоставляет источники внешних команд."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=(26, 20), style="App.TFrame")
        configure_app_style(self.winfo_toplevel())
        self.columnconfigure(0, weight=1)
        self._build_header()
        self._build_input()
        self._build_data()
        self._build_actions()
        self._build_status()
        self._apply_initial_config()

    def _build_header(self) -> None:
        ttk.Label(
            self,
            text="Вычисление числа",
            style="Title.TLabel",
        ).grid(row=0, column=0, sticky="w")
        ttk.Label(
            self,
            text="CIAO · 3.5.1 · номер булева кортежа по схеме Горнера: d := 2d + x[i]",
            style="Subtitle.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(2, 14))

    def _build_input(self) -> None:
        card = make_card(self)
        card.grid(row=2, column=0, sticky="ew")
        card.columnconfigure(1, weight=1)
        card.columnconfigure(3, weight=1)

        ttk.Label(card, text="Кортеж x₁ … xₙ", style="Section.TLabel").grid(
            row=0,
            column=0,
            sticky="w",
        )
        self._bits = tk.StringVar(
            master=self,
            value=", ".join(map(str, INITIAL_BITS)),
        )
        self.bits_entry = ttk.Entry(
            card,
            textvariable=self._bits,
            width=24,
            style="App.TEntry",
            font=(FONT, 11),
        )
        self.bits_entry.grid(row=1, column=0, sticky="ew", padx=(0, 18), pady=(8, 0))

        ttk.Label(card, text="Режим", style="Section.TLabel").grid(
            row=0,
            column=2,
            sticky="w",
        )
        self._mode = tk.StringVar(master=self, value=_INITIAL_MODE.title)
        self.mode_box = ttk.Combobox(
            card,
            textvariable=self._mode,
            values=tuple(mode.title for mode in CalculationMode),
            state="readonly",
            width=19,
            style="App.TCombobox",
            font=(FONT, 10),
        )
        self.mode_box.grid(row=1, column=2, sticky="ew", pady=(8, 0))
        ttk.Label(
            card,
            text="Допустимы 1011, «1, 0, 1, 1» или «[1, 0, 1, 1]». Каждый элемент — только 0 или 1.",
            style="CardMuted.TLabel",
        ).grid(row=2, column=0, columnspan=4, sticky="w", pady=(10, 0))

    def _build_data(self) -> None:
        card = make_card(self)
        card.grid(row=3, column=0, sticky="nsew", pady=(14, 0))
        card.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)

        top = ttk.Frame(card, style="Card.TFrame")
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(0, weight=1)
        ttk.Label(top, text="Модель Controller", style="Section.TLabel").grid(
            row=0,
            column=0,
            sticky="w",
        )
        self._n_label = ttk.Label(top, text="", style="CardMuted.TLabel")
        self._n_label.grid(row=0, column=1, sticky="e")

        self._value_label = ttk.Label(card, text="", style="Code.TLabel")
        self._value_label.grid(row=1, column=0, sticky="w", pady=(14, 0))
        self._formula_label = ttk.Label(card, text="", style="Card.TLabel")
        self._formula_label.grid(row=2, column=0, sticky="w", pady=(6, 0))

        self._bits_caption = ttk.Label(card, text="", style="CardMuted.TLabel")
        self._bits_caption.grid(row=3, column=0, sticky="w", pady=(14, 4))
        self._strip = BitStrip(card, width=820, height=72)
        self._strip.grid(row=4, column=0, sticky="ew")

        bottom = ttk.Frame(card, style="Card.TFrame")
        bottom.grid(row=5, column=0, sticky="ew", pady=(12, 0))
        bottom.columnconfigure(0, weight=1)
        self._progress_label = ttk.Label(
            bottom,
            text="",
            style="Value.TLabel",
        )
        self._progress_label.grid(row=0, column=0, sticky="w")
        self._counters_label = ttk.Label(
            bottom,
            text="",
            style="Counter.TLabel",
            justify="right",
        )
        self._counters_label.grid(row=0, column=1, sticky="e")

    def _build_actions(self) -> None:
        actions = ttk.Frame(self, style="App.TFrame")
        actions.grid(row=4, column=0, sticky="w", pady=(14, 0))
        self.start_button = ttk.Button(
            actions,
            text="Запустить",
            style="App.TButton",
        )
        self.next_button = ttk.Button(
            actions,
            text="Следующий шаг",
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
            wraplength=900,
            justify="left",
        )
        self._status.grid(row=5, column=0, sticky="w", pady=(12, 0))

    def _apply_initial_config(self) -> None:
        self.render_data(_INITIAL_DATA)
        self.render_controls(_INITIAL_CONTROLS)
        self.render_status(_INITIAL_STATUS)

    def read_start_input(self) -> StartInput:
        return StartInput(
            bits=parse_bits(self._bits.get()),
            mode=CalculationMode.from_title(self._mode.get()),
        )

    def render_data(self, presentation: TupleDataPresentation) -> None:
        self._n_label.configure(text=f"n = {presentation.n}")
        self._value_label.configure(text=f"d = {presentation.value}")
        if presentation.current_bit is not None:
            self._formula_label.configure(
                text=(
                    f"d := 2 · {presentation.previous_value} + "
                    f"{presentation.current_bit} = {presentation.value}"
                )
            )
        else:
            self._formula_label.configure(text="d := 0 — цикл ещё не начат")

        processed = presentation.processed
        self._bits_caption.configure(
            text=(
                f"x[1..{presentation.n}] · старший разряд слева · "
                f"обработано {processed} из {presentation.n}"
            )
        )
        self._strip.render(
            presentation.bits,
            active=(processed - 1) if processed > 0 else None,
            accent_count=processed,
            empty_text="Нет битов",
            start_index=1,
        )
        self._progress_label.configure(
            text=f"Обработано разрядов: {processed} / {presentation.n}"
        )
        next_i = min(processed + 1, presentation.n + 1)
        self._counters_label.configure(
            text=(
                f"tick Controller: {presentation.tick_count}\n"
                f"следующий i: {next_i} · x = ({presentation.binary_string})₂"
            )
        )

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
        self.bits_entry.configure(
            state="normal" if presentation.input_enabled else "disabled"
        )
        self.mode_box.configure(
            state="readonly" if presentation.mode_enabled else "disabled"
        )

    def render_status(self, presentation: StatusPresentation) -> None:
        self._status.configure(text=presentation.text)

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message, parent=self)


__all__ = ["INITIAL_BITS", "TupleNumberWindow"]
