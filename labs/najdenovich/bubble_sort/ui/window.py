"""Tkinter-окно визуализации BubbleSort."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import (
    ArraySnapshot,
    ControlsPresentation,
    StartInput,
    StatusPresentation,
)


def parse_array(text: str) -> StartInput:
    raw = text.strip()
    if not raw:
        raise ValueError("Массив пуст")
    
    result: list[int] = []
    for i, elem in enumerate(raw.split(",")):
        token = elem.strip()
        try:
            result.append(int(token))
        except ValueError:
            if len(token) < 1:
                raise ValueError(f"Лишняя запятая вместо элемента № {i+1}")
            raise ValueError(f"Некорректное число: {token!r}")

    return StartInput(A=tuple(result))


class BubbleSortApp(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)

        self.canvas = tk.Canvas(self, width=620, height=200, bg="white")
        self.canvas.pack(pady=10)

        inp = ttk.Frame(self)
        inp.pack(pady=4)
        ttk.Label(inp, text="A[]:").pack(side=tk.LEFT)
        self.entry_A = ttk.Entry(inp, width=52)
        self.entry_A.insert(0, "9, 2, 7, 4, 5, 6, 3, 8, 1")
        self.entry_A.pack(side=tk.LEFT, padx=5)

        btn = ttk.Frame(self)
        btn.pack(pady=6)
        self.btn_start_step = ttk.Button(btn, text="Старт (пошагово)")
        self.btn_start_auto = ttk.Button(btn, text="Старт (авто)")
        self.btn_step = ttk.Button(btn, text="Шаг")
        self.btn_reset = ttk.Button(btn, text="Сброс")
        for b in (self.btn_start_step, self.btn_start_auto, self.btn_step, self.btn_reset):
            b.pack(side=tk.LEFT, padx=4)

        self.lbl_status = ttk.Label(self, text="")
        self.lbl_status.pack(pady=6)

        self.reset()

    def reset(self) -> None:
        self.canvas.delete("all")
        self.render_status(StatusPresentation("Введите массив и нажмите «Старт»", "blue"))
        self._apply_controls(ControlsPresentation(
            inputs_enabled=True,
            start_step_enabled=True,
            start_auto_enabled=True,
            step_enabled=False,
            reset_enabled=False,
        ))

    def read_start_input(self) -> StartInput:
        return parse_array(self.entry_A.get().strip())

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message)

    def render_data(self, snapshot: ArraySnapshot) -> None:
        self.canvas.delete("all")
        self._draw_array(list(snapshot.A), snapshot.j)

    def render_controls(self, presentation: ControlsPresentation) -> None:
        self._apply_controls(presentation)

    def render_status(self, presentation: StatusPresentation) -> None:
        self.lbl_status.configure(text=presentation.text, foreground=presentation.color)

    def _apply_controls(self, pres: ControlsPresentation) -> None:
        self.entry_A.configure(state="normal" if pres.inputs_enabled else "disabled")
        self.btn_start_step.configure(state="normal" if pres.start_step_enabled else "disabled")
        self.btn_start_auto.configure(state="normal" if pres.start_auto_enabled else "disabled")
        self.btn_step.configure(state="normal" if pres.step_enabled else "disabled")
        self.btn_reset.configure(state="normal" if pres.reset_enabled else "disabled")

    def _draw_array(self, A: list[int], j: int) -> None:
        n = len(A)
        if n == 0:
            return
        cell_w, cell_h = 50, 50
        total_w = n * cell_w
        start_x = (620 - total_w) // 2
        y = 70
        for idx, val in enumerate(A):
            x = start_x + idx * cell_w
            color = "#FFD700" if idx == j else "#F0F0F0"
            self.canvas.create_rectangle( x, y, x + cell_w, y + cell_h, fill=color, outline="black", width=2)
            self.canvas.create_text(x + cell_w / 2, y + cell_h / 2, text=str(val), font=("Arial", 14, "bold"))
            self.canvas.create_text(x + cell_w / 2, y + cell_h + 15, text=str(idx), font=("Arial", 9))


__all__ = ["BubbleSortApp", "parse_array"]