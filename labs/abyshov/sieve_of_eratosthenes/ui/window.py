"""Числовая сетка: множество B, простые и вычеркнутые кратные."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from ...ui_support import StepWindow
from ..contracts import StartInput, Frame, ControlsPresentation


class Window(StepWindow):
    TITLE = "Решето Эратосфена"
    INPUT_LABEL = "n:"
    DEFAULT = "50"
    HELP = "Выбираем x = min(B), выдаём x и вычёркиваем его кратные начиная с x²."

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.frame: Frame | None = None
        self.details = ttk.Label(self.body, text="Серый — в B; зелёный — простое; красный — вычеркнуто; синяя рамка — текущий шаг.", wraplength=820)
        self.details.grid(row=0, column=0, sticky="w", pady=(0, 8))
        grid = ttk.Frame(self.body)
        grid.grid(row=1, column=0, sticky="nsew")
        grid.rowconfigure(0, weight=1)
        grid.columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(grid, bg="#ffffff", highlightthickness=0)
        scroll = ttk.Scrollbar(grid, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scroll.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        self.canvas.bind("<Configure>", lambda event: self._draw())
        self.result = ttk.Label(self.body, wraplength=820)
        self.result.grid(row=2, column=0, sticky="w", pady=(8, 0))

    def read_start_input(self) -> StartInput:
        n = int(self.input_var.get().strip())
        if n > 300:
            raise ValueError("Для визуализации выберите n от 2 до 300")
        return StartInput(n)

    def render_data(self, frame: Frame) -> None:
        self.frame = frame
        self._draw()
        self.result.configure(text="Простые: " + (", ".join(map(str, frame.primes)) or "—"))
        if frame.phase == "initial":
            text = "B = {2, 3, …, n}."
            self.canvas.yview_moveto(0)
        elif frame.phase == "prime":
            text = f"x = min(B) = {frame.x}; выдаём x; y = x² = {frame.y}."
        elif frame.phase == "multiple":
            note = "вычёркиваем" if frame.was_present else "уже было вычеркнуто"
            text = f"x = {frame.x}; y = {frame.removed}: {note}. Следующее y = {frame.y}."
        else:
            text = f"B пусто. Найдено простых чисел: {len(frame.primes)}."
        self.status.configure(text=f"{text}   |B| = {len(frame.B)}; tick = {frame.tick_count}")

    def _draw(self) -> None:
        self.canvas.delete("all")
        if self.frame is None:
            return
        frame = self.frame
        columns = 12
        width = max(self.canvas.winfo_width(), 100)
        cell = max(38, (width - 10) / columns)
        height = 32
        rows = (frame.n - 1 + columns - 1) // columns
        self.canvas.configure(scrollregion=(0, 0, width, rows * height + 8))
        primes = set(frame.primes)
        active = frame.x if frame.phase == "prime" else frame.removed if frame.phase == "multiple" else None
        for number in range(2, frame.n + 1):
            row, col = divmod(number - 2, columns)
            x, y = 5 + col * cell, 4 + row * height
            color = "#d8f3dc" if number in primes else "#edf0f3" if number in frame.B else "#f5d5d5"
            self.canvas.create_rectangle(x + 2, y + 2, x + cell - 2, y + height - 2,
                                         fill=color, outline="#1864ab" if number == active else "#c5cbd2",
                                         width=3 if number == active else 1)
            self.canvas.create_text(x + cell/2, y + height/2, text=str(number), fill="#172b3b")
            if number not in primes and number not in frame.B:
                self.canvas.create_line(x + cell/2 - 12, y + height/2, x + cell/2 + 12, y + height/2, fill="#9e3030")
        if active is not None and rows * height > self.canvas.winfo_height():
            row = (active - 2) // columns
            top, bottom = self.canvas.yview()
            fraction = row / rows
            if fraction < top or (row + 1) / rows > bottom:
                self.canvas.yview_moveto(max(0, fraction - 0.1))

    def render_controls(self, presentation: ControlsPresentation) -> None:
        self.apply_controls(presentation.can_start, presentation.can_step)
