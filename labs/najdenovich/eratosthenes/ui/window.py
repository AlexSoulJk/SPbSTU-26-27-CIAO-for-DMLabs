"""Tkinter-окно визуализации решета Эратосфена."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Optional

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import (
    ControlsPresentation,
    SieveSnapshot,
    StartInput,
    StatusPresentation,
)

MAX_N = 100


class EratosthenesApp(ttk.Frame, BaseWindow):
    COLS = 10
    CANVAS_W = 620
    CANVAS_H = 380
    PADDING = 15

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)

        self.canvas = tk.Canvas(self, width=self.CANVAS_W, height=self.CANVAS_H, bg="white")
        self.canvas.pack(pady=10)

        inp = ttk.Frame(self)
        inp.pack(pady=4)
        ttk.Label(inp, text=f"n (2..{MAX_N}):").pack(side=tk.LEFT)
        self.entry_n = ttk.Entry(inp, width=10)
        self.entry_n.insert(0, "30")
        self.entry_n.pack(side=tk.LEFT, padx=5)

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
        self.render_status(StatusPresentation("Введите n и нажмите «Старт»", "blue"))
        self._apply_controls(ControlsPresentation(
            inputs_enabled=True,
            start_step_enabled=True,
            start_auto_enabled=True,
            step_enabled=False,
            reset_enabled=False,
        ))

    def read_start_input(self) -> StartInput:
        text = self.entry_n.get().strip()
        if not text:
            raise ValueError("Введите n")
        try:
            n = int(text)
        except ValueError:
            raise ValueError("n должно быть целым числом")
        if n < 2:
            raise ValueError("n должно быть >= 2")
        if n > MAX_N:
            raise ValueError(f"n слишком велико (максимум {MAX_N})")
        return StartInput(n=n)

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message)

    def _apply_controls(self, pres: ControlsPresentation) -> None:
        self.entry_n.configure(state="normal" if pres.inputs_enabled else "disabled")
        self.btn_start_step.configure(state="normal" if pres.start_step_enabled else "disabled")
        self.btn_start_auto.configure(state="normal" if pres.start_auto_enabled else "disabled")
        self.btn_step.configure(state="normal" if pres.step_enabled else "disabled")
        self.btn_reset.configure(state="normal" if pres.reset_enabled else "disabled")

    def render_data(self, snapshot: SieveSnapshot) -> None:
        self._render_sieve(
            snapshot.n,
            set(snapshot.primes),
            set(snapshot.remaining),
            snapshot.current_x,
            snapshot.current_y,
        )

    def render_controls(self, pres: ControlsPresentation) -> None:
        self._apply_controls(pres)

    def render_status(self, pres: StatusPresentation) -> None:
        self.lbl_status.configure(text=pres.text, foreground=pres.color)

    def _render_sieve(self, n: int, primes: set, B: set, current_x: Optional[int], current_y: Optional[int]) -> None:
        canvas = self.canvas
        canvas.delete("all")

        if n < 2:
            return

        all_nums = set(range(2, n + 1))
        crossed = all_nums - B - primes

        cols = self.COLS
        rows = (n - 1 + cols - 1) // cols

        avail_w = self.CANVAS_W - 2 * self.PADDING
        avail_h = self.CANVAS_H - 2 * self.PADDING
        cell = min(58, avail_w // cols, avail_h // max(rows, 1))
        if cell < 20:
            cell = 20
        padding = self.PADDING

        for num in range(2, n + 1):
            idx = num - 2
            row = idx // cols
            col = idx % cols
            cx = padding + col * cell + cell // 2
            cy = padding + row * cell + cell // 2

            if num in primes:
                fill = "#90EE90"
                text_color = "black"
            elif num in crossed:
                fill = "#FFB6C1"
                text_color = "#666666"
            elif num in B:
                fill = "white"
                text_color = "black"
            else:
                fill = "#F0F0F0"
                text_color = "gray"

            r = cell // 2 - 4
            canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=fill, outline="#333333", width=2)
            if num == current_x:
                canvas.create_oval(cx - r - 4, cy - r - 4, cx + r + 4, cy + r + 4, outline="orange", width=4)
            if num == current_y:
                canvas.create_oval(cx - r - 4, cy - r - 4, cx + r + 4, cy + r + 4, outline="blue", width=4)
            canvas.create_text(cx, cy, text=str(num), font=("Arial", max(8, cell // 5), "bold"), fill=text_color)
            if num in crossed:
                canvas.create_line(cx - r + 2, cy, cx + r - 2, cy, fill="#cc0000", width=3)


__all__ = ["EratosthenesApp"]