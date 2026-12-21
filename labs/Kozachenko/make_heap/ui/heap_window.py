"""Окно Tkinter для Окучивания (MakeHeap)."""
import tkinter as tk
from tkinter import messagebox
from ..contracts import (
    HeapInput, DataPresentation, ControlsPresentation, StatusPresentation,
    parse_values,
)


class HeapWindow(tk.Frame):
    def __init__(self, root):
        super().__init__(root)
        self.pack(fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(self, width=800, height=400, bg="white")
        self.canvas.pack(pady=10)

        self.status_label = tk.Label(self, text="Введите массив и нажмите «Старт».", font=("Arial", 14))
        self.status_label.pack(pady=5)

        self.input_frame = tk.Frame(self)
        self.input_frame.pack(pady=5)
        tk.Label(self.input_frame, text="Массив:").pack(side=tk.LEFT)
        self.arr_entry = tk.Entry(self.input_frame, width=30)
        self.arr_entry.insert(0, "3, 12, 6, 8, 4, 3, 5")
        self.arr_entry.pack(side=tk.LEFT, padx=5)

        self.mode_var = tk.StringVar(value="step")
        tk.Radiobutton(self.input_frame, text="Пошаговый", variable=self.mode_var, value="step").pack(side=tk.LEFT)
        tk.Radiobutton(self.input_frame, text="До конца", variable=self.mode_var, value="auto").pack(side=tk.LEFT)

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

    def read_input(self) -> HeapInput:
        values = parse_values(self.arr_entry.get())
        if values is None:
            messagebox.showerror("Ошибка", "Введите целые числа через запятую или пробел.")
            return HeapInput(values=(), mode=self.mode_var.get())
        return HeapInput(values=values, mode=self.mode_var.get())

    def _draw_tree(self, values, i, l, r, m, swapped):
        self.canvas.delete("all")
        n = len(values)
        if n == 0:
            return
        cell = 40
        levels = (n).bit_length()
        width = self.canvas.winfo_width() or 800
        positions = {}

        def draw_node(idx, x, y):
            left = 2 * idx
            right = 2 * idx + 1
            for child in (left, right):
                if child <= n:
                    cx = x + (width // (2 ** (y // 60 + 1))) * (-1 if child == left else 1)
                    cy = y + 60
                    self.canvas.create_line(x, y, cx, cy)
                    draw_node(child, cx, cy)

        # Простое размещение: корень по центру, дети — со смещением
        def place(idx, x, y, dx):
            if idx > n:
                return
            positions[idx] = (x, y)
            place(2 * idx, x - dx, y + 60, dx // 2)
            place(2 * idx + 1, x + dx, y + 60, dx // 2)

        place(1, width // 2, 40, 200)
        for idx, (x, y) in positions.items():
            val = values[idx - 1]
            if idx == i:
                color = "lightblue"
            elif idx in (l, r):
                color = "lightgreen"
            elif idx == m:
                color = "orange"
            elif swapped and idx in (i, m):
                color = "red"
            else:
                color = "white"
            self.canvas.create_oval(x - cell // 2, y - cell // 2, x + cell // 2, y + cell // 2,
                                    fill=color, outline="black")
            self.canvas.create_text(x, y, text=str(val))
        # Соединения
        for idx, (x, y) in positions.items():
            for child in (2 * idx, 2 * idx + 1):
                if child in positions:
                    cx, cy = positions[child]
                    self.canvas.create_line(x, y, cx, cy)

    def show_data(self, data: DataPresentation):
        self._draw_tree(data.values, data.i, data.l, data.r, data.m, data.swapped)

    def show_btns(self, btns: ControlsPresentation):
        self.btn_start.config(state="normal" if btns.start else "disabled")
        self.arr_entry.config(state="normal" if btns.inp else "disabled")
        self.btn_next.config(state="normal" if btns.next else "disabled")
        self.btn_reset.config(state="normal" if btns.reset else "disabled")
        self.btn_finish.config(state="normal" if btns.finish else "disabled")

    def show_status(self, st: StatusPresentation):
        self.status_label.config(text=st.text)

    def close_window(self) -> None:
        self.winfo_toplevel().destroy()

    def show_error(self, error: Exception) -> None:
        messagebox.showerror("Ошибка", str(error))