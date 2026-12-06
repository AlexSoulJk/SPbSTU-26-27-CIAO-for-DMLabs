"""Tkinter-окно для визуализации алгоритма «Сортировка пузырьком»."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import (
    BubbleSnapshot,
    CalculationMode,
    ControlsPresentation,
    StartInput,
)


class BubbleWindow(ttk.Frame, BaseWindow):
    """Отображает столбчатую диаграмму массива и сравниваемую пару элементов."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(4, weight=1)

        inputs = ttk.Frame(self)
        inputs.grid(row=0, column=0, sticky="ew")
        ttk.Label(inputs, text="Массив (через запятую или пробел):").grid(row=0, column=0, sticky="w")
        self._array_var = tk.StringVar(self, value="7, 3, 9, 1, 5, 2, 8, 4")
        self.array_entry = ttk.Entry(inputs, textvariable=self._array_var, width=42)
        self.array_entry.grid(row=0, column=1, padx=8, sticky="ew")

        mode_frame = ttk.Frame(self)
        mode_frame.grid(row=1, column=0, sticky="w", pady=(6, 0))
        ttk.Label(mode_frame, text="Режим:").grid(row=0, column=0, padx=(0, 6))
        self._mode_var = tk.StringVar(self, value=CalculationMode.STEP_BY_STEP.value)
        self.step_radio = ttk.Radiobutton(
            mode_frame,
            text="По шагам",
            variable=self._mode_var,
            value=CalculationMode.STEP_BY_STEP.value,
        )
        self.step_radio.grid(row=0, column=1, padx=(0, 8))
        self.auto_radio = ttk.Radiobutton(
            mode_frame,
            text="До конца",
            variable=self._mode_var,
            value=CalculationMode.RUN_TO_COMPLETION.value,
        )
        self.auto_radio.grid(row=0, column=2)

        actions = ttk.Frame(self)
        actions.grid(row=2, column=0, sticky="w", pady=8)
        self.start_button = ttk.Button(actions, text="Начать")
        self.start_button.grid(row=0, column=0, padx=(0, 8))
        self.next_button = ttk.Button(actions, text="Следующий шаг", state="disabled")
        self.next_button.grid(row=0, column=1, padx=(0, 8))
        self.reset_button = ttk.Button(actions, text="Сброс")
        self.reset_button.grid(row=0, column=2)

        self.status = ttk.Label(self, text="Введите массив и нажмите «Начать»")
        self.status.grid(row=3, column=0, sticky="w", pady=(0, 6))

        self.canvas = tk.Canvas(self, width=600, height=340, background="white")
        self.canvas.grid(row=4, column=0, sticky="nsew")
        self.reset()

    def reset(self) -> None:
        self.canvas.delete("all")
        self.status.configure(text="Введите массив и нажмите «Начать»")
        self.render_controls(ControlsPresentation(True, False, True, True))

    def read_start_input(self) -> StartInput:
        raw = self._array_var.get().replace(",", " ").split()
        if not raw:
            raise ValueError("Введите хотя бы одно целое число")
        try:
            values = tuple(int(token) for token in raw)
        except ValueError as error:
            raise ValueError("Массив должен состоять из целых чисел") from error
        if len(values) > 25:
            raise ValueError("Допускается не более 25 элементов")
        return StartInput(values, CalculationMode(self._mode_var.get()))

    def render_controls(self, controls: ControlsPresentation) -> None:
        self.start_button.configure(state="normal" if controls.start_enabled else "disabled")
        self.next_button.configure(state="normal" if controls.next_enabled else "disabled")
        self.array_entry.configure(state="normal" if controls.inputs_enabled else "disabled")
        mode_state = "normal" if controls.mode_enabled else "disabled"
        self.step_radio.configure(state=mode_state)
        self.auto_radio.configure(state=mode_state)

    def render_status(self, snapshot: BubbleSnapshot) -> None:
        if snapshot.finished:
            self.status.configure(
                text=f"Вычисление завершено: {list(snapshot.values)}. "
                "Для нового запуска нажмите «Сброс»."
            )
            return
        assert snapshot.compared_pair is not None
        left, right = snapshot.compared_pair
        action_text = "выполнен обмен" if snapshot.swapped else "обмен не требуется"
        self.status.configure(
            text=f"Проход i={snapshot.i}, пара индексов ({left}, {right}) — {action_text}"
        )

    def render_bars(self, snapshot: BubbleSnapshot) -> None:
        self.canvas.delete("all")
        values = snapshot.values
        n = len(values)
        if n == 0:
            return
        w = 600
        h = 340
        pad_x = 24
        pad_top = 30
        pad_bottom = 34
        usable_w = w - 2 * pad_x
        usable_h = h - pad_top - pad_bottom
        bar_w = max(14, usable_w / n - 6)
        step = usable_w / n

        min_val = min(values)
        max_val = max(values)
        span = max(1, max_val - min(0, min_val))
        sorted_from = n - snapshot.i
        pair = set(snapshot.compared_pair) if snapshot.compared_pair is not None else set()

        for idx, val in enumerate(values):
            x0 = pad_x + idx * step + (step - bar_w) / 2
            x1 = x0 + bar_w
            norm = (val - min(0, min_val)) / span
            bar_h = max(16, norm * usable_h)
            y1 = h - pad_bottom
            y0 = y1 - bar_h
            if snapshot.finished or idx >= sorted_from:
                fill = "#a5d6a7"
                outline = "#2e7d32"
            elif idx in pair:
                fill = "#ffab91" if snapshot.swapped else "#fff59d"
                outline = "#d84315" if snapshot.swapped else "#f9a825"
            else:
                fill = "#90caf9"
                outline = "#1565c0"
            self.canvas.create_rectangle(x0, y0, x1, y1, fill=fill, outline=outline, width=2)
            self.canvas.create_text((x0 + x1) / 2, y0 - 10, text=str(val), font=("Segoe UI", 10, "bold"))
            self.canvas.create_text((x0 + x1) / 2, y1 + 14, text=f"[{idx}]", font=("Segoe UI", 8))

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror("Ошибка ввода", error.message)
