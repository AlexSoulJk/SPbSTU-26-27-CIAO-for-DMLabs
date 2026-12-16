"""Окно Tkinter для визуализатора Кода Грея."""
import tkinter as tk
from tkinter import messagebox
from ..contracts import (
    GrayInput, DataPresentation, ControlsPresentation, StatusPresentation,
)


class GrayWindow(tk.Frame):
    def __init__(self, root):
        super().__init__(root)
        self.pack(fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(self, width=800, height=300, bg="white")
        self.canvas.pack(pady=10)

        self.status_label = tk.Label(self, text="", font=("Arial", 14))
        self.status_label.pack(pady=5)

        self.input_frame = tk.Frame(self)
        self.input_frame.pack(pady=5)
        tk.Label(self.input_frame, text="n =").pack(side=tk.LEFT)
        self.n_entry = tk.Entry(self.input_frame, width=5)
        self.n_entry.insert(0, "3")
        self.n_entry.pack(side=tk.LEFT, padx=5)

        self.controls_frame = tk.Frame(self)
        self.controls_frame.pack(pady=10)

        self.btn_start = tk.Button(self.controls_frame, text="Старт", width=12)
        self.btn_start.pack(side=tk.LEFT, padx=5)
        self.btn_next = tk.Button(self.controls_frame, text="Шаг", width=12)
        self.btn_next.pack(side=tk.LEFT, padx=5)
        self.btn_reset = tk.Button(self.controls_frame, text="Сброс", width=12)
        self.btn_reset.pack(side=tk.LEFT, padx=5)
        self.btn_finish = tk.Button(self.controls_frame, text="Завершить", width=12)
        self.btn_finish.pack(side=tk.LEFT, padx=5)

    def read_input(self) -> GrayInput:
        try:
            n = int(self.n_entry.get())
        except ValueError:
            n = 3
        return GrayInput(n=n)

    def show_data(self, data: DataPresentation):
        self.canvas.delete("all")
        cell = 60
        x0 = 80
        y0 = 120
        for idx, bit in enumerate(data.G):
            x = x0 + idx * cell
            color = "lightblue" if (idx + 1) == data.p else "white"
            self.canvas.create_rectangle(x, y0, x + cell, y0 + cell, fill=color, outline="black")
            self.canvas.create_text(x + cell // 2, y0 + cell // 2, text=str(bit))
        self.canvas.create_text(x0 - 30, y0 + cell // 2, text="G")

    def show_btns(self, btns: ControlsPresentation):
        self.btn_start.config(state="normal" if btns.start else "disabled")
        self.n_entry.config(state="normal" if btns.inp else "disabled")
        self.btn_next.config(state="normal" if btns.next else "disabled")
        self.btn_reset.config(state="normal" if btns.reset else "disabled")
        self.btn_finish.config(state="normal" if btns.finish else "disabled")

    def show_status(self, st: StatusPresentation):
        self.status_label.config(text=st.text)

    def show_error(self, error: Exception) -> None:
        messagebox.showerror("Ошибка", str(error))