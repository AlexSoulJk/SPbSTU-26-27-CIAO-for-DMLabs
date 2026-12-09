"""История делений и текущая пара чисел."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from ...ui_support import StepWindow
from ..contracts import StartInput, Frame, ControlsPresentation


class Window(StepWindow):
    TITLE = "Алгоритм Евклида"
    INPUT_LABEL = "a, b:"
    DEFAULT = "1071, 462"
    HELP = "На каждом шаге вычисляется остаток r = a mod b, затем (a, b) заменяется на (b, r)."

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.summary = ttk.Label(self.body, font=("TkDefaultFont", 16, "bold"))
        self.summary.grid(row=0, column=0, sticky="w", pady=(0, 12))
        table_frame = ttk.Frame(self.body)
        table_frame.grid(row=1, column=0, sticky="nsew")
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)
        self.table = ttk.Treeview(table_frame, columns=("k", "a", "b", "r", "next"), show="headings")
        for col, title, width in zip(("k", "a", "b", "r", "next"),
                                     ("Шаг", "a до", "b до", "Остаток r", "Новая пара (a, b)"),
                                     (60, 130, 130, 130, 260)):
            self.table.heading(col, text=title)
            self.table.column(col, width=width, minwidth=45, anchor="center")
        scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        self.table.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

    def read_start_input(self) -> StartInput:
        parts = self.input_var.get().replace(",", " ").split()
        if len(parts) != 2:
            raise ValueError("Введите два натуральных числа, например 1071, 462")
        a, b = map(int, parts)
        if max(a, b) > 10**12:
            raise ValueError("Для удобства отображения введите числа не больше 10¹²")
        return StartInput(a, b)

    def render_data(self, frame: Frame) -> None:
        self.summary.configure(text=f"a = {frame.a}     b = {frame.b}     tick = {frame.tick_count}")
        if frame.phase == "initial":
            for item in self.table.get_children():
                self.table.delete(item)
            text = "Начальная пара. Проверяем условие b > 0."
        elif frame.phase == "division":
            a, b = frame.previous
            item = self.table.insert("", "end", values=(frame.iterations, a, b, frame.r, f"({frame.a}, {frame.b})"))
            self.table.see(item)
            text = f"{a} = {a // b} × {b} + {frame.r}. Новая пара: ({frame.a}, {frame.b})."
        else:
            text = f"b = 0. Готово: НОД = {frame.a}. Итераций: {frame.iterations}; tick = {frame.tick_count}."
        self.status.configure(text=text)

    def render_controls(self, presentation: ControlsPresentation) -> None:
        self.apply_controls(presentation.can_start, presentation.can_step)
