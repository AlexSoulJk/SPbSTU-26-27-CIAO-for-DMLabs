"""Общая визуальная тема и небольшие Tk-виджеты для трёх демо."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Iterable


BG = "#F3F5FA"
SURFACE = "#FFFFFF"
INK = "#182230"
MUTED = "#667085"
LINE = "#D8DFEC"
ACCENT = "#3157D5"
ACCENT_SOFT = "#E8EDFF"
TEAL = "#0B8F7B"
TEAL_SOFT = "#E3F5F1"
WARN = "#B54708"
GOOD = "#067647"

FONT = "Segoe UI"
MONO = "Consolas"


def configure_app_style(root: tk.Misc) -> None:
    """Задаёт единую светлую тему; безопасно вызывать для каждого окна."""

    root.configure(background=BG)
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure("App.TFrame", background=BG)
    style.configure("Card.TFrame", background=SURFACE)
    style.configure("App.TLabel", background=BG, foreground=INK, font=(FONT, 10))
    style.configure("Card.TLabel", background=SURFACE, foreground=INK, font=(FONT, 10))
    style.configure(
        "Title.TLabel",
        background=BG,
        foreground=INK,
        font=(FONT, 22, "bold"),
    )
    style.configure(
        "Subtitle.TLabel",
        background=BG,
        foreground=MUTED,
        font=(FONT, 10),
    )
    style.configure(
        "Section.TLabel",
        background=SURFACE,
        foreground=INK,
        font=(FONT, 11, "bold"),
    )
    style.configure(
        "CardMuted.TLabel",
        background=SURFACE,
        foreground=MUTED,
        font=(FONT, 10),
    )
    style.configure(
        "Counter.TLabel",
        background=SURFACE,
        foreground=MUTED,
        font=(FONT, 9),
    )
    style.configure(
        "Value.TLabel",
        background=SURFACE,
        foreground=INK,
        font=(FONT, 15, "bold"),
    )
    style.configure(
        "Code.TLabel",
        background=SURFACE,
        foreground=ACCENT,
        font=(MONO, 24, "bold"),
    )
    style.configure(
        "Status.TLabel",
        background=BG,
        foreground=MUTED,
        font=(FONT, 10),
    )
    style.configure(
        "App.TButton",
        background=ACCENT,
        foreground="#FFFFFF",
        borderwidth=0,
        focusthickness=0,
        padding=(14, 8),
        font=(FONT, 10, "bold"),
    )
    style.map(
        "App.TButton",
        background=[("active", "#2445B5"), ("disabled", "#AAB7DD")],
        foreground=[("disabled", "#F4F6FF")],
    )
    style.configure(
        "Secondary.TButton",
        background=SURFACE,
        foreground=INK,
        bordercolor=LINE,
        lightcolor=LINE,
        darkcolor=LINE,
        borderwidth=1,
        padding=(14, 8),
        font=(FONT, 10),
    )
    style.map(
        "Secondary.TButton",
        background=[("active", "#EEF2FA"), ("disabled", "#F4F5F8")],
        foreground=[("disabled", "#A6AEBD")],
    )
    style.configure(
        "App.TEntry",
        fieldbackground=SURFACE,
        foreground=INK,
        bordercolor=LINE,
        lightcolor=LINE,
        darkcolor=LINE,
        padding=7,
    )
    style.configure(
        "App.TCombobox",
        fieldbackground=SURFACE,
        foreground=INK,
        bordercolor=LINE,
        lightcolor=LINE,
        darkcolor=LINE,
        padding=6,
    )
    style.map(
        "App.TCombobox",
        fieldbackground=[("readonly", SURFACE), ("disabled", "#EEF1F6")],
        foreground=[("disabled", "#8D96A8")],
    )
    style.configure("Card.TCheckbutton", background=SURFACE, foreground=INK)


def make_card(master: tk.Misc, *, padding: int = 18) -> ttk.Frame:
    card = ttk.Frame(master, style="Card.TFrame", padding=padding)
    return card


def set_button_state(button: ttk.Button, *, visible: bool, enabled: bool) -> None:
    """Скрывает/показывает кнопку и меняет её состояние."""

    if visible:
        button.grid()
    else:
        button.grid_remove()
    button.state(["!disabled"] if enabled else ["disabled"])


class BitStrip(tk.Canvas):
    """Полоса битов с подсветкой обработанных разрядов и активного бита."""

    def __init__(self, master: tk.Misc, *, width: int = 760, height: int = 70) -> None:
        super().__init__(
            master,
            width=width,
            height=height,
            background=SURFACE,
            highlightthickness=0,
            bd=0,
        )
        self._bits: tuple[int, ...] = ()
        self._active: int | None = None
        self._accent_count = 0
        self._empty_text = "Пока пусто"
        self._start_index = 0
        self.bind("<Configure>", self._on_configure)

    def render(
        self,
        bits: Iterable[int],
        *,
        active: int | None = None,
        accent_count: int | None = None,
        empty_text: str = "Пока пусто",
        start_index: int = 0,
    ) -> None:
        self._bits = tuple(bits)
        self._active = active
        self._accent_count = (
            len(self._bits) if accent_count is None else max(0, accent_count)
        )
        self._empty_text = empty_text
        self._start_index = start_index
        self._draw()

    def _on_configure(self, _event: tk.Event[tk.Misc]) -> None:
        self._draw()

    def _draw(self) -> None:
        self.delete("all")
        width = max(self.winfo_width(), int(self.cget("width")))
        height = max(self.winfo_height(), int(self.cget("height")))
        if not self._bits:
            self.create_text(
                width // 2,
                height // 2,
                text=self._empty_text,
                fill=MUTED,
                font=(FONT, 10),
            )
            return

        count = len(self._bits)
        gap = 8 if count <= 24 else 3
        cell = min(42, max(14, (width - 12 - gap * (count - 1)) // count))
        total = count * cell + (count - 1) * gap
        if total > width - 8:
            gap = 2
            cell = max(8, (width - 12 - gap * (count - 1)) // count)
            total = count * cell + (count - 1) * gap
        x0 = max(4, (width - total) // 2)
        y0 = 8
        box_height = 34
        for index, bit in enumerate(self._bits):
            x = x0 + index * (cell + gap)
            is_active = index == self._active
            is_done = index < self._accent_count
            fill = ACCENT_SOFT if is_done else "#F5F7FB"
            outline = ACCENT if is_active else LINE
            self.create_rectangle(
                x,
                y0,
                x + cell,
                y0 + box_height,
                fill=fill,
                outline=outline,
                width=2 if is_active else 1,
            )
            font_size = 16 if cell >= 30 else max(8, cell - 10)
            self.create_text(
                x + cell / 2,
                y0 + box_height / 2,
                text=str(bit),
                fill=INK,
                font=(MONO, font_size, "bold"),
            )
            if cell >= 22:
                self.create_text(
                    x + cell / 2,
                    y0 + box_height + 12,
                    text=str(index + self._start_index),
                    fill=MUTED,
                    font=(FONT, 8),
                )


__all__ = [
    "ACCENT",
    "ACCENT_SOFT",
    "BG",
    "BitStrip",
    "FONT",
    "GOOD",
    "INK",
    "LINE",
    "MONO",
    "MUTED",
    "SURFACE",
    "TEAL",
    "TEAL_SOFT",
    "WARN",
    "configure_app_style",
    "make_card",
    "set_button_state",
]

