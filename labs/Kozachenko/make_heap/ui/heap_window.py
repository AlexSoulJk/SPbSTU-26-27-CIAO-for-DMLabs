"""Окно Tkinter для визуализатора Окучивания."""
import tkinter as tk
from tkinter import messagebox
from ..contracts import (
    CalculationMode, ControlsPresentation, DataPresentation,
    StartInput, StatusPresentation,
)


class HeapWindow(tk.Frame):
    def __init__(self, root):
        super().__init__(root)
        self.pack(fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(self, width=800, height=300, bg="white")
        self.canvas.pack(pady=10)

        self.status_label = tk.Label(self, text="", font=("Arial", 14))
        self.status_label.pack(pady=5)

        self.controls_frame = tk.Frame(self)
        self.controls_frame.pack(pady=10)

        self.buttons = {}
        self._build_controls()

    def _build_controls(self):
        for name, text in [
            ("init", "Старт"),
            ("next", "Шаг"),
            ("reset", "Сброс"),
            ("finish", "Завершить"),
        ]:
            btn = tk.Button(self.controls_frame, text=text, width=12)
            btn.pack(side=tk.LEFT, padx=5)
            self.buttons[name] = btn

    def read_start_input(self) -> StartInput:
        # Пример данных; можно заменить на поля ввода
        values = (3, 12, 6, 8, 4, 3, 5)
        mode = CalculationMode.STEP_BY_STEP
        return StartInput(values=values, mode=mode)

    def render_data(self, data: DataPresentation):
        self.canvas.delete("all")
        for idx, val in enumerate(data.values):
            x = 50 + idx * 60
            y = 150
            color = (
                "lightblue" if idx == data.i - 1
                else ("lightgreen" if idx == data.m - 1 else "white")
            )
            self.canvas.create_oval(x, y, x + 40, y + 40, fill=color, outline="black")
            self.canvas.create_text(x + 20, y + 20, text=str(val))

    def render_controls(self, controls: ControlsPresentation):
        self.buttons["init"].config(
            state="normal" if controls.show_init else "disabled"
        )
        self.buttons["next"].config(
            state="normal" if controls.next_enabled else "disabled"
        )
        self.buttons["reset"].config(
            state="normal" if controls.show_reset else "disabled"
        )
        self.buttons["finish"].config(
            state="normal" if controls.show_finish else "disabled"
        )

    def render_status(self, status: StatusPresentation):
        self.status_label.config(text=status.text)

    def show_error(self, error: Exception) -> None:
        messagebox.showerror("Ошибка", str(error))