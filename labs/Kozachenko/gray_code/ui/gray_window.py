"""Окно Tkinter для Кода Грея."""
import tkinter as tk
from tkinter import messagebox
from ..contracts import (
    GrayInput, DataPresentation, ControlsPresentation, StatusPresentation,
    validate_n,
)


class GrayWindow(tk.Frame):
    def __init__(self, root):
        super().__init__(root)
        self.pack(fill=tk.BOTH, expand=True)

        self.table_container = tk.Frame(self)
        self.table_container.pack(pady=10, fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(self.table_container, height=300, highlightthickness=0)
        self.scrollbar = tk.Scrollbar(self.table_container, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.table_frame = tk.Frame(self.canvas)
        self.canvas.create_window((0, 0), window=self.table_frame, anchor="nw")
        self.table_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )

        self.status_label = tk.Label(
            self, text="Выберите n (1..8) и нажмите «Старт».", font=("Arial", 14)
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

        self.row_labels: list[tk.Label] = []
        self.code_labels: list[tk.Label] = []
        self._table_size = 0

    def read_input(self) -> GrayInput:
        try:
            n = int(self.n_entry.get())
        except ValueError:
            messagebox.showerror("Ошибка", "n должно быть целым числом от 1 до 8.")
            return GrayInput(n=-1, mode=self.mode_var.get())
        err = validate_n(n)
        if err:
            messagebox.showerror("Ошибка", err)
            return GrayInput(n=-1, mode=self.mode_var.get())
        return GrayInput(n=n, mode=self.mode_var.get())

    def _ensure_table(self, size: int):
        if self._table_size == size:
            return
        for w in self.table_frame.winfo_children():
            w.destroy()
        self.row_labels.clear()
        self.code_labels.clear()

        tk.Label(self.table_frame, text="№", width=4).grid(row=0, column=0)
        tk.Label(self.table_frame, text="Код", width=12).grid(row=0, column=1)

        for idx in range(size):
            rl = tk.Label(self.table_frame, text=str(idx), width=4)
            rl.grid(row=idx + 1, column=0)
            cl = tk.Label(self.table_frame, text="", width=12, font=("Courier", 12))
            cl.grid(row=idx + 1, column=1)
            self.row_labels.append(rl)
            self.code_labels.append(cl)

        self._table_size = size

    def show_data(self, data: DataPresentation):
        self._ensure_table(len(data.codes))
        for idx, code in enumerate(data.codes):
            bg = "lightblue" if idx == data.current else "white"
            self.row_labels[idx].config(text=str(idx), bg=bg)
            self.code_labels[idx].config(text=code, bg=bg)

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