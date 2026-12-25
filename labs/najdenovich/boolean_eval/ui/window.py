"""Tkinter-окно визуализации BooleanEval."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Optional

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import (
    ControlsPresentation,
    Node,
    StartInput,
    StatusPresentation,
    parse_tree,
    validate_tree,
)


class BooleanEvalApp(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.node_positions: dict = {}

        self.canvas = tk.Canvas(self, width=620, height=380, bg="white")
        self.canvas.pack(pady=10)

        inp = ttk.Frame(self)
        inp.pack(pady=4)
        ttk.Label(inp, text="Дерево:").grid(row=0, column=0, sticky="e")
        self.entry_tree = ttk.Entry(inp, width=52)
        self.entry_tree.insert(0, "(v0 (v1 0 1) (v2 (v3 0 0) 0))")
        self.entry_tree.grid(row=0, column=1, padx=5)

        ttk.Label(inp, text="x[]:").grid(row=1, column=0, sticky="e")
        self.entry_x = ttk.Entry(inp, width=52)
        self.entry_x.insert(0, "1,1,0,1")
        self.entry_x.grid(row=1, column=1, padx=5)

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
        self.node_positions = {}
        self.render_status(StatusPresentation("Введите дерево и x[], нажмите «Старт»", "blue"))
        self._apply_controls(ControlsPresentation(
            inputs_enabled=True,
            start_step_enabled=True,
            start_auto_enabled=True,
            step_enabled=False,
            reset_enabled=False,
        ))

    def read_start_input(self) -> StartInput:
        tree = parse_tree(self.entry_tree.get().strip())
        xs = []
        for s in self.entry_x.get().replace(" ", "").split(","):
            if s:
                try:
                    xs.append(int(s))
                except ValueError:
                    raise ValueError(
                        f"Некорректное значение x[]: {s!r}. "
                        "Ожидалось целое число"
                    )
        validate_tree(tree, xs)
        return StartInput(tree=tree, xs=xs)

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message)

    def _apply_controls(self, pres: ControlsPresentation) -> None:
        state = "normal" if pres.inputs_enabled else "disabled"
        self.entry_tree.configure(state=state)
        self.entry_x.configure(state=state)
        self.btn_start_step.configure(state="normal" if pres.start_step_enabled else "disabled")
        self.btn_start_auto.configure(state="normal" if pres.start_auto_enabled else "disabled")
        self.btn_step.configure(state="normal" if pres.step_enabled else "disabled")
        self.btn_reset.configure(state="normal" if pres.reset_enabled else "disabled")

    def render_data(self, T: Optional[Node], path: str) -> None:
        self.canvas.delete("all")
        self.node_positions = {}
        if T is not None:
            self._draw(T, 310, 40, 150, "")
        self._draw_highlight(path)

    def render_controls(self, pres: ControlsPresentation) -> None:
        self._apply_controls(pres)

    def render_status(self, pres: StatusPresentation) -> None:
        self.lbl_status.configure(text=pres.text, foreground=pres.color)

    def _draw(self, node, x, y, dx, path):
        if node is None:
            return
        self.node_positions[path] = (x, y)
        color = "white"
        if node.l is None and node.r is None:
            color = "#90EE90" if node.i == 1 else "#F08080"
        self.canvas.create_oval(x - 22, y - 22, x + 22, y + 22, fill=color, outline="black", width=2)
        text = (
            f"v{node.v}"
            if (node.l is not None or node.r is not None)
            else f"{node.i}"
        )
        self.canvas.create_text(x, y, text=text, font=("Arial", 11, "bold"))
        if node.l is not None:
            self.canvas.create_line(x - 5, y + 20, x - dx, y + 40, arrow=tk.LAST)
            self._draw(node.l, x - dx, y + 60, dx // 2, path + "L")
        if node.r is not None:
            self.canvas.create_line(x + 5, y + 20, x + dx, y + 40, arrow=tk.LAST)
            self._draw(node.r, x + dx, y + 60, dx // 2, path + "R")

    def _draw_highlight(self, path: str) -> None:
        if path not in self.node_positions:
            return
        x, y = self.node_positions[path]
        self.canvas.create_oval(x - 27, y - 27, x + 27, y + 27, outline="red", width=3, tags="highlight")


__all__ = ["BooleanEvalApp"]