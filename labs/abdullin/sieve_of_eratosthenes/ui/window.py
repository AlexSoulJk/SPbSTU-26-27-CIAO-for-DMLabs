"""Tkinter-окно для визуализации алгоритма Решето Эратосфена."""

from __future__ import annotations

import math
import tkinter as tk
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import ControlsPresentation, SieveSnapshot, StartInput


class SieveWindow(ttk.Frame, BaseWindow):
    """Отображает сетку чисел 2..n, найденные простые и вычеркнутые кратные."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)

        inputs = ttk.Frame(self)
        inputs.grid(row=0, column=0, sticky="w")
        ttk.Label(inputs, text="Верхняя граница n (2..150):").grid(row=0, column=0)
        self._limit_var = tk.StringVar(self, value="30")
        ttk.Entry(inputs, textvariable=self._limit_var, width=8).grid(row=0, column=1, padx=6)

        actions = ttk.Frame(self)
        actions.grid(row=1, column=0, sticky="w", pady=8)
        self.start_button = ttk.Button(actions, text="Начать")
        self.start_button.grid(row=0, column=0, padx=(0, 8))
        self.next_button = ttk.Button(actions, text="Следующий шаг", state="disabled")
        self.next_button.grid(row=0, column=1, padx=(0, 8))
        self.reset_button = ttk.Button(actions, text="Сброс")
        self.reset_button.grid(row=0, column=2)

        self.status = ttk.Label(self, text="Введите n и нажмите «Начать»")
        self.status.grid(row=2, column=0, sticky="w", pady=(0, 6))

        self.canvas = tk.Canvas(self, width=620, height=380, background="white")
        self.canvas.grid(row=3, column=0, sticky="nsew")

        self.primes_label = ttk.Label(self, text="Простые числа: —", wraplength=600)
        self.primes_label.grid(row=4, column=0, sticky="w", pady=(8, 0))
        self.reset()

    def reset(self) -> None:
        self.canvas.delete("all")
        self.status.configure(text="Введите n и нажмите «Начать»")
        self.primes_label.configure(text="Простые числа: —")
        self.render_controls(ControlsPresentation(True, False))

    def read_start_input(self) -> StartInput:
        try:
            n = int(self._limit_var.get().strip())
        except ValueError as error:
            raise ValueError("n должно быть целым числом") from error
        if not 2 <= n <= 150:
            raise ValueError("n должно быть от 2 до 150")
        return StartInput(n)

    def render_controls(self, controls: ControlsPresentation) -> None:
        self.start_button.configure(state="normal" if controls.start_enabled else "disabled")
        self.next_button.configure(state="normal" if controls.next_enabled else "disabled")

    def render_status(self, snapshot: SieveSnapshot) -> None:
        if snapshot.finished:
            self.status.configure(text=f"Готово! Найдено {len(snapshot.primes)} простых чисел.")
        else:
            self.status.configure(
                text=f"Выбрано простое число x = {snapshot.current_prime}; "
                f"нажмите «Следующий шаг» для вычёркивания кратных."
            )
        primes_text = ", ".join(map(str, snapshot.primes)) if snapshot.primes else "—"
        self.primes_label.configure(text=f"Простые числа: {primes_text}")

    def render_grid(self, snapshot: SieveSnapshot) -> None:
        self.canvas.delete("all")
        n = snapshot.limit
        cols = min(15, max(5, math.ceil(math.sqrt(n))))
        cell_w = 38
        cell_h = 34
        pad = 12
        primes_set = set(snapshot.primes)
        for num in range(2, n + 1):
            idx = num - 2
            row = idx // cols
            col = idx % cols
            x0 = pad + col * cell_w
            y0 = pad + row * cell_h
            x1 = x0 + cell_w - 4
            y1 = y0 + cell_h - 4
            if num == snapshot.current_prime:
                fill = "#ffd54f"
                outline = "#e65100"
                width = 2
            elif num in primes_set:
                fill = "#a5d6a7"
                outline = "#2e7d32"
                width = 1
            elif num in snapshot.candidates:
                fill = "#ffffff"
                outline = "#546e7a"
                width = 1
            else:
                fill = "#eceff1"
                outline = "#b0bec5"
                width = 1
            self.canvas.create_rectangle(x0, y0, x1, y1, fill=fill, outline=outline, width=width)
            self.canvas.create_text((x0 + x1) / 2, (y0 + y1) / 2, text=str(num), font=("Segoe UI", 10))

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror("Ошибка ввода", error.message)
