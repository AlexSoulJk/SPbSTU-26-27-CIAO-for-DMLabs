import tkinter as tk
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import Snapshot, StartInput


class Window(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=10)

        ttk.Label(self, text="n:").pack()
        self.n_input = ttk.Spinbox(self, from_=1, to=8, width=5)
        self.n_input.set(3)
        self.n_input.pack()

        self.init_button = ttk.Button(self, text="Начать")
        self.init_button.pack(pady=5)

        self.next_button = ttk.Button(self, text="Следующий шаг")
        self.next_button.pack(pady=5)
        self.next_button.state(["disabled"])

        self.table = ttk.Treeview(self, columns=("step", "ij", "gi", "gj", "m"), show="headings", height=16)
        self.table.heading("step", text="Шаг")
        self.table.heading("ij", text="(i, j)")
        self.table.heading("gi", text="G(i)")
        self.table.heading("gj", text="G(j)")
        self.table.heading("m", text="M[i, j]")
        self.table.pack()

        self.status = ttk.Label(self)
        self.status.pack()

    def read_start_input(self) -> StartInput:
        try:
            n = int(self.n_input.get())
        except ValueError:
            messagebox.showerror("Ошибка", "n должно быть целым числом", parent=self)
            raise
        if n < 1:
            messagebox.showerror("Ошибка", "n должно быть не меньше 2", parent=self)
            raise
        return StartInput(n)

    def show_cell(self, snapshot: Snapshot) -> None:
        self.init_button.state(["disabled"])
        self.next_button.state(["!disabled"])
        self.status.configure(text=f"i = {snapshot.i}, j = {snapshot.j}")

    def show_map(self, M: list[list[list[bool]]]) -> None:
        self.next_button.state(["disabled"])
        self.table.delete(*self.table.get_children())
        step = 0
        for i in range(len(M)):
            for j in range(len(M[i])):
                if M[i][j]:
                    step += 1
                    code = "".join("1" if bit else "0" for bit in M[i][j])
                    half = len(code) // 2
                    self.table.insert("", "end", values=(step, f"({i}, {j})", code[:half], code[half:], code))

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message, parent=self)


__all__ = ["Window"]
