"""Окно Tkinter для Карты Карно."""
import tkinter as tk
from tkinter import messagebox
from ..contracts import (
    KarnaughInput, DataPresentation, ControlsPresentation, StatusPresentation,
    validate_n,
)


class KarnaughWindow(tk.Frame):
    def __init__(self, root):
        super().__init__(root)
        self.pack(fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(self, width=800, height=400, bg="white")
        self.canvas.pack(pady=10)

        self.status_label = tk.Label(
            self, text="Выберите n (1..6) и нажмите «Старт».", font=("Arial", 14)
        )
        self.status_label.pack(pady=5)

        self.input_frame = tk.Frame(self)
        self.input_frame.pack(pady=5)
        tk.Label(self.input_frame, text="n =").pack(side=tk.LEFT)
        self.n_entry = tk.Entry(self.input_frame, width=5)
        self.n_entry.insert(0, "3")
        self.n_entry.pack(side=tk.LEFT, padx=5)

        self.mode_var = tk.StringVar(value="step")
        self.rb_step = tk.Radiobutton(
            self.input_frame, text="Пошаговый", variable=self.mode_var, value="step"
        )
        self.rb_step.pack(side=tk.LEFT)
        self.rb_auto = tk.Radiobutton(
            self.input_frame, text="До конца", variable=self.mode_var, value="auto"
        )
        self.rb_auto.pack(side=tk.LEFT)

        self.controls_frame = tk.Frame(self)
        self.controls_frame.pack(pady=10)

        self.btn_start = tk.Button(self.controls_frame, text="Старт", width=12)
        self.btn_start.pack(side=tk.LEFT, padx=5)
        self.btn_next = tk.Button(self.controls_frame, text="Шаг", width=12, state="disabled")
        self.btn_next.pack(side=tk.LEFT, padx=5)
        self.btn_reset = tk.Button(self.controls_frame, text="Сброс", width=12, state="disabled")
        self.btn_reset.pack(side=tk.LEFT, padx=5)
        self.btn_finish = tk.Button(self.controls_frame, text="Завершить", width=12)
        self.btn_finish.pack(side=tk.LEFT, padx=5)

    def read_input(self) -> KarnaughInput:
        try:
            n = int(self.n_entry.get())
        except ValueError:
            messagebox.showerror("Ошибка", "n должно быть целым числом от 1 до 6.")
            return KarnaughInput(n=-1, mode=self.mode_var.get())
        err = validate_n(n)
        if err:
            messagebox.showerror("Ошибка", err)
            return KarnaughInput(n=-1, mode=self.mode_var.get())
        return KarnaughInput(n=n, mode=self.mode_var.get())

    def show_data(self, data: DataPresentation):
        self.canvas.delete("all")
        cell = 50
        x0 = 80
        y0 = 60
        for j, code in enumerate(data.col_codes):
            x = x0 + j * cell + cell // 2
            self.canvas.create_text(x, y0 - 15, text=code)
        for i in range(data.r):
            y = y0 + i * cell
            if i < len(data.row_codes):
                self.canvas.create_text(x0 - 25, y + cell // 2, text=data.row_codes[i])
            for j in range(data.c):
                x = x0 + j * cell
                val = data.matrix[i][j] if i < len(data.matrix) and j < len(data.matrix[i]) else ""
                color = "lightblue" if (data.cur_i == i and data.cur_j == j) else "white"
                self.canvas.create_rectangle(x, y, x + cell, y + cell, fill=color, outline="black")
                self.canvas.create_text(x + cell // 2, y + cell // 2, text=val)

    def show_btns(self, btns: ControlsPresentation):
        self.btn_start.config(state="normal" if btns.start else "disabled")
        self.n_entry.config(state="normal" if btns.inp else "disabled")
        state = "normal" if btns.inp else "disabled"
        self.rb_step.config(state=state)
        self.rb_auto.config(state=state)
        self.btn_next.config(state="normal" if btns.next else "disabled")
        self.btn_reset.config(state="normal" if btns.reset else "disabled")
        self.btn_finish.config(state="normal" if btns.finish else "disabled")

    def show_status(self, st: StatusPresentation):
        self.status_label.config(text=st.text)

    def close_window(self) -> None:
        self.winfo_toplevel().destroy()

    def show_error(self, error: Exception) -> None:
        messagebox.showerror("Ошибка", str(error))