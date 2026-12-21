"""Tkinter Window алгоритма 1.3.2 без доступа к Runtime."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import (
    AlgorithmPhase,
    BinaryDataPresentation,
    CalculationMode,
    ControlsPresentation,
    StartInput,
    StatusPresentation,
    ViewStage,
    idle_controls,
)
from .theme import (
    FONT,
    BitStrip,
    configure_app_style,
    make_card,
    set_button_state,
)

INITIAL_NUMBER = 6

_INITIAL_MODE = CalculationMode.STEP_BY_STEP
_INITIAL_DATA = BinaryDataPresentation(
    original=INITIAL_NUMBER,
    number=INITIAL_NUMBER,
    bits=(),
    binary=None,
    stage=ViewStage.INITIAL,
    index=0,
    tick_count=0,
    phase=AlgorithmPhase.IDLE,
    mode=_INITIAL_MODE,
)
_INITIAL_CONTROLS = idle_controls()
_INITIAL_STATUS = StatusPresentation(
    "Введите N и нажмите «Запустить». Пошаговый режим передаёт Controller по одному tick."
)

_STAGE_TITLES = {
    ViewStage.INITIAL: "ожидание входа",
    ViewStage.DIGIT: "show_digit — запись очередного остатка",
    ViewStage.RESULT: "show_result — показ накопленного кода",
}


class BinaryCodeWindow(ttk.Frame, BaseWindow):
    """Отображает DTO View и служит источником внешних команд."""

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
            text="Двоичный код числа",
            style="Title.TLabel",
        ).grid(row=0, column=0, sticky="w")
        ttk.Label(
            self,
            text="CIAO · 1.3.2 · Controller делит N на 2, View показывает digit → result → ret_comp",
            style="Subtitle.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(2, 14))

    def _build_input(self) -> None:
        card = make_card(self)
        card.grid(row=2, column=0, sticky="ew")
        card.columnconfigure(1, weight=1)
        card.columnconfigure(3, weight=1)

        ttk.Label(card, text="Целое N ≥ 0", style="Section.TLabel").grid(
            row=0,
            column=0,
            sticky="w",
        )
        self._number = tk.StringVar(master=self, value=str(INITIAL_NUMBER))
        self.number_entry = ttk.Entry(
            card,
            textvariable=self._number,
            width=18,
            style="App.TEntry",
            font=(FONT, 11),
        )
        self.number_entry.grid(row=1, column=0, sticky="ew", padx=(0, 18), pady=(8, 0))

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
            text="Пошагово: один tick по кнопке. Автоматически: Controller сам планирует следующий tick.",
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
        self._original_label = ttk.Label(
            top,
            text="",
            style="CardMuted.TLabel",
        )
        self._original_label.grid(row=0, column=1, sticky="e")

        self._number_label = ttk.Label(card, text="", style="Value.TLabel")
        self._number_label.grid(row=1, column=0, sticky="w", pady=(14, 0))
        self._formula_label = ttk.Label(card, text="", style="Card.TLabel")
        self._formula_label.grid(row=2, column=0, sticky="w", pady=(6, 0))

        self._bits_caption = ttk.Label(card, text="", style="CardMuted.TLabel")
        self._bits_caption.grid(row=3, column=0, sticky="w", pady=(14, 4))
        self._bits = BitStrip(card, width=820, height=72)
        self._bits.grid(row=4, column=0, sticky="ew")

        result_row = ttk.Frame(card, style="Card.TFrame")
        result_row.grid(row=5, column=0, sticky="ew", pady=(12, 0))
        result_row.columnconfigure(0, weight=1)
        self._binary_label = ttk.Label(result_row, text="", style="Code.TLabel")
        self._binary_label.grid(row=0, column=0, sticky="w")
        self._counters_label = ttk.Label(
            result_row,
            text="",
            style="Counter.TLabel",
            justify="right",
        )
        self._counters_label.grid(row=0, column=1, sticky="e")

        self._stage_label = ttk.Label(card, text="", style="CardMuted.TLabel")
        self._stage_label.grid(row=6, column=0, sticky="w", pady=(10, 0))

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
        raw = self._number.get().strip()
        if not raw:
            raise ValueError("Введите целое N ≥ 0")
        try:
            number = int(raw)
        except ValueError as error:
            raise ValueError("N должно быть целым числом без пробелов и дробной части") from error
        return StartInput(number=number, mode=CalculationMode.from_title(self._mode.get()))

    def render_data(self, presentation: BinaryDataPresentation) -> None:
        self._original_label.configure(text=f"Исходное N = {presentation.original}")
        self._number_label.configure(text=f"Текущее N = {presentation.number}")

        if presentation.last_bit is not None:
            previous = presentation.number * 2 + presentation.last_bit
            self._formula_label.configure(
                text=(
                    f"{previous} mod 2 = {presentation.last_bit}   ·   "
                    f"{previous} div 2 = {presentation.number}"
                )
            )
        elif presentation.stage is ViewStage.RESULT:
            self._formula_label.configure(
                text="N = 0: условие цикла ложно, новых остатков нет"
            )
        else:
            self._formula_label.configure(text="Деление ещё не выполнялось")

        bits = presentation.bits
        if bits:
            self._bits_caption.configure(
                text=(
                    f"bits: {len(bits)} шт. · порядок хранения — от младшего "
                    f"разряда к старшему · активный индекс {len(bits) - 1}"
                )
            )
        else:
            self._bits_caption.configure(text="bits = [] — массив пока пуст")
        self._bits.render(
            bits,
            active=(len(bits) - 1) if bits else None,
            accent_count=len(bits),
            empty_text="Остатков пока нет — биты появятся после первой проверки N > 0",
            start_index=0,
        )

        if presentation.binary is None:
            self._binary_label.configure(text="Код: —")
        else:
            self._binary_label.configure(text=f"Код: {presentation.binary_with_base}")
        self._counters_label.configure(
            text=(
                f"tick Controller: {presentation.tick_count}\n"
                f"idx: {presentation.index} · битов: {len(bits)}"
            )
        )
        self._stage_label.configure(text=f"View: {_STAGE_TITLES[presentation.stage]}")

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
        self.number_entry.configure(
            state="normal" if presentation.input_enabled else "disabled"
        )
        self.mode_box.configure(
            state="readonly" if presentation.mode_enabled else "disabled"
        )

    def render_status(self, presentation: StatusPresentation) -> None:
        self._status.configure(text=presentation.text)

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message, parent=self)


__all__ = ["BinaryCodeWindow", "INITIAL_NUMBER"]
