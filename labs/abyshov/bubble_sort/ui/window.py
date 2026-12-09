"""Столбчатая визуализация массива и текущего сравнения."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from ...ui_support import StepWindow
from ..contracts import StartInput, Frame, ControlsPresentation


class Window(StepWindow):
    TITLE = "Сортировка пузырьком"
    INPUT_LABEL = "Массив A:"
    DEFAULT = "8, -3, 5, 1, 7, 2, 0, 5"
    HELP = "Сравниваем соседние A[j], A[j+1]; при строгом неравенстве A[j] > A[j+1] меняем их местами."

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.frame: Frame | None = None
        self.details = ttk.Label(self.body, text="Синий — массив; оранжевый — сравнение; красный — обмен; зелёный — готовая часть.", wraplength=820)
        self.details.grid(row=0, column=0, sticky="w", pady=(0, 8))
        self.canvas = tk.Canvas(self.body, bg="#ffffff", highlightthickness=0)
        self.canvas.grid(row=1, column=0, sticky="nsew")
        self.canvas.bind("<Configure>", lambda event: self._draw())
        self.stats = ttk.Label(self.body, wraplength=820)
        self.stats.grid(row=2, column=0, sticky="w", pady=(8, 0))

    def read_start_input(self) -> StartInput:
        values = tuple(map(int, self.input_var.get().replace(",", " ").split()))
        if len(values) > 24 or any(abs(value) > 9999 for value in values):
            raise ValueError("Для визуализации: не более 24 чисел от −9999 до 9999")
        return StartInput(values)

    def render_data(self, frame: Frame) -> None:
        self.frame = frame
        self._draw()
        self.stats.configure(text=f"i = {frame.i}; j = {frame.j}; сравнений = {frame.comparisons}; обменов = {frame.swaps}; tick = {frame.tick_count}")
        if frame.phase == "initial":
            text = f"Исходный массив: {list(frame.A)}."
        elif frame.phase == "compare":
            left, right = frame.before
            j, k = frame.compared
            text = f"A[{j}] = {left}, A[{k}] = {right}. " + ("Обмен." if frame.swapped else "Обмен не нужен.")
        else:
            text = f"Готово: {list(frame.A)}"
        self.status.configure(text=text)

    def _draw(self) -> None:
        self.canvas.delete("all")
        if self.frame is None:
            return
        frame = self.frame
        if not frame.A:
            self.canvas.create_text(100, 40, text="Пустой массив", fill="#172b3b")
            return
        w, h = max(self.canvas.winfo_width(), 100), max(self.canvas.winfo_height(), 100)
        lo, hi = min(0, min(frame.A)), max(0, max(frame.A))
        span = max(hi - lo, 1)
        scale = max(h - 72, 20) / span
        zero = 28 + hi * scale if hi else 28
        if lo == hi == 0:
            zero = h / 2
        self.canvas.create_line(10, zero, w - 10, zero, fill="#82909c", dash=(4, 3))
        slot = (w - 24) / len(frame.A)
        for index, value in enumerate(frame.A):
            center = 12 + (index + 0.5) * slot
            half = slot * 0.35
            endpoint = zero - value * scale
            if value == 0:
                endpoint = zero - 3
            if frame.phase == "done" or index >= len(frame.A) - frame.i:
                fill = "#39a06a"
            elif frame.phase == "compare" and index in frame.compared:
                fill = "#dc6060" if frame.swapped else "#f0aa45"
            else:
                fill = "#528ecf"
            self.canvas.create_rectangle(center - half, min(zero, endpoint), center + half,
                                         max(zero, endpoint), fill=fill, outline="")
            label_y = endpoint - 11 if value >= 0 else endpoint + 11
            self.canvas.create_text(center, label_y, text=str(value), fill="#172b3b",
                                    font=("TkDefaultFont", 9 if slot < 40 else 11))
            self.canvas.create_text(center, h - 14, text=str(index), fill="#667788")

    def render_controls(self, presentation: ControlsPresentation) -> None:
        self.apply_controls(presentation.can_start, presentation.can_step)
