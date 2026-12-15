import tkinter as tk
import math
from tkinter import messagebox, ttk


from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import SnapshotDraw, StartInput


class Window(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=10)

        ttk.Label(self, text="Вероятности (через пробел):").pack()
        self.p_input = ttk.Entry(self)
        self.p_input.insert(0, "0.3 0.3 0.15 0.05 0.05 0.05 0.04 0.03 0.01 0.01 0.01")
        self.p_input.pack(fill="x", padx=20)

        self.init_button = ttk.Button(self, text="Начать")
        self.init_button.pack(pady=5)

        self.next_button = ttk.Button(self, text="Следующий шаг")
        self.next_button.pack(pady=5)
        self.next_button.state(["disabled"])

        self.end_button = ttk.Button(self, text="До конца")
        self.end_button.pack(pady=5)
        self.end_button.state(["disabled"])

        self.reset_button = ttk.Button(self, text="Сброс")
        self.reset_button.pack(pady=5)
        self.reset_button.state(["disabled"])

        self.table = ttk.Treeview(self, columns=("step", "prop", "code", "ell"), show="headings", height=16)
        self.table.heading("step", text="Индекс")
        self.table.heading("prop", text="Вер-ть")
        self.table.heading("code", text="Текущий код")
        self.table.heading("ell", text="Текущая ell")
        self.table.pack()

        self.status = ttk.Label(self)
        self.status.pack()

    def read_start_input(self) -> StartInput:
        text = self.p_input.get().replace(",", " ")
        try:
            P = sorted((float(x) for x in text.split()), reverse=True)
        except ValueError:
            raise ValueError("Вводите только числа через пробел")
        if len(P) < 2:
            raise ValueError("Необходимо не меньше 2 чисел")
        for p in P:
            if p <= 0:
                raise ValueError("Все веса должны быть положительны")
            elif p == float('+inf') or math.isnan(p):
                raise ValueError("Все веса должны быть конечны")
            
        if sum(P) > 1.000001:
            s = sum(P)
            P = [d/s for d in P]
        return StartInput(P)

    def show(self, snapshot: SnapshotDraw) -> None:
        self.p_input.state(["disabled"])
        self.end_button.state(["!disabled"])        
        self.reset_button.state(["!disabled"])
        self.init_button.state(["disabled"])
        self.next_button.state(["!disabled"])
        self.status.configure(text=f"[b,e] = [{snapshot.b + 1}, {snapshot.e + 1}], median: {snapshot.m}, ticks: {snapshot.ticks}")
        self.table.delete(*self.table.get_children())
        step = 0
        for i in range(len(snapshot.C)):
            if snapshot.C[i]:
                step += 1
                code = "".join("1" if bit else "0" if bit is not None else "" for bit in snapshot.C[i])
                self.table.insert("", "end", values=(step, snapshot.P[i], code, snapshot.ell[i]))

    def show_final(self, snapshot: SnapshotDraw) -> None:
        self.end_button.state(["disabled"])
        self.next_button.state(["disabled"])
        self.status.configure(text=f"Готово, ticks: {snapshot.ticks}")
        self.table.delete(*self.table.get_children())
        step = 0
        for i in range(len(snapshot.C)):
            if snapshot.C[i]:
                step += 1
                code = "".join("1" if bit else "0" if bit is not None else "" for bit in snapshot.C[i])
                self.table.insert("", "end", values=(step, snapshot.P[i], code, snapshot.ell[i]))
    
    def show_reset(self) -> None:
        self.p_input.state(["!disabled"])
        self.reset_button.state(["disabled"])
        self.next_button.state(["disabled"])
        self.init_button.state(["!disabled"])
        self.end_button.state(["!disabled"])
        self.table.delete(*self.table.get_children())
        self.status.configure(text="")

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message, parent=self)


__all__ = ["Window"]

