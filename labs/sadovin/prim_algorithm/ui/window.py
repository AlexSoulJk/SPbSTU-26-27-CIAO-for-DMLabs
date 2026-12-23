import math
import tkinter as tk
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import StartInput, Snapshot

SIZE = 420
RADIUS = 160
NODE = 16


class Window(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=10)
        self.n: int = 0
        self.C: list[list[float]] = []

        left = ttk.Frame(self)
        left.grid(row=0, column=0)
        right = ttk.Frame(self)
        right.grid(row=0, column=1, padx=10, sticky="n")

        ttk.Label(left, text="Число вершин:").pack()
        self.n_input = ttk.Spinbox(left, from_=2, to=12, width=5)
        self.n_input.set(5)
        self.n_input.pack()
        self.create_button = ttk.Button(left, text="Создать", command=self.create_graph)
        self.create_button.pack(pady=3)

        ttk.Label(left, text="Ребро: i j вес").pack()
        self.edge_input = ttk.Entry(left, width=15)
        self.edge_input.pack()
        self.add_button = ttk.Button(left, text="Добавить ребро", command=self.add_edge)
        self.add_button.pack(pady=3)

        self.canvas = tk.Canvas(left, width=SIZE, height=SIZE, bg="white")
        self.canvas.pack(pady=5)

        self.init_button = ttk.Button(right, text="Начать")
        self.init_button.pack(pady=5)

        self.next_button = ttk.Button(right, text="Следующий шаг")
        self.next_button.pack(pady=5)
        self.next_button.state(["disabled"])

        self.end_button = ttk.Button(right, text="До конца")
        self.end_button.pack(pady=5)
        self.end_button.state(["disabled"])

        self.reset_button = ttk.Button(right, text="Сброс")
        self.reset_button.pack(pady=5)
        self.reset_button.state(["disabled"])
   
        self.table = ttk.Treeview(right, columns=("v", "a", "b"), show="headings", height=12)
        self.table.heading("v", text="v")
        self.table.heading("a", text="a[v]")
        self.table.heading("b", text="b[v]")
        for name in ("v", "a", "b"):
            self.table.column(name, width=70, anchor="center")
        self.table.pack()

        self.status = ttk.Label(right)
        self.status.pack(pady=5)

    def create_graph(self) -> None:
        try:
            self.n = int(self.n_input.get())
        except ValueError:
            messagebox.showerror("Ошибка", "n должно быть целым чисчлом")
            return
        if self.n < 2:
            messagebox.showerror("Ошибка", "n должно быть не меньше 2")
            return
        self.C = [[float('+inf') for _ in range(self.n)] for _ in range(self.n)]
        self.draw(set(), set())

    def add_edge(self) -> None:
        try:
            u, v, w = self.edge_input.get().split()
            u, v, w = int(u), int(v), float(w)
        except ValueError:
            messagebox.showerror("Ошибка", "Введите в виде: индекс индекс вес", parent=self)
            return
        if not (0 <= u < self.n and 0 <= v < self.n):
            messagebox.showerror("Ошибка", "Индексы вершин вне диапазона", parent=self)
            return
        if u == v:
            messagebox.showerror("Ошибка", "Индексы вершин должны быть различны", parent=self)
            return
        if not math.isfinite(w) or w < 0:
            messagebox.showerror("Ошибка", "Вес должен быть конечным неотрицательным числом")
            return
        if self.C[u][v] != math.inf:
            messagebox.showerror("Ошибка", "Такое ребро уже есть", parent=self)
            return
        self.C[u][v] = w
        self.C[v][u] = w
        self.edge_input.delete(0, "end")
        self.draw(set(), set())

    def draw(self, S: set[int], T: set[tuple[int, int]]) -> None:
        self.canvas.delete("all")
        points = []
        for v in range(self.n):
            angle = 2 * math.pi * v / self.n - math.pi / 2
            points.append((SIZE / 2 + RADIUS * math.cos(angle), SIZE / 2 + RADIUS * math.sin(angle)))

        for i in range(self.n):
            for j in range(i + 1, self.n):
                if self.C[i][j] < float('+inf'):
                    x1, y1 = points[i]
                    x2, y2 = points[j]
                    self.canvas.create_line(x1, y1, x2, y2, fill="green" if (i, j) in T else "gray", width = 4 if (i, j) in T else 1)
                    self.canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2 + 5, text=f"{self.C[i][j]}", fill="blue")

        for v, (x, y) in enumerate(points):
            self.canvas.create_oval(x - NODE, y - NODE, x + NODE, y + NODE, fill="lightgreen" if v in S else "white", outline="black")
            self.canvas.create_text(x, y, text=str(v), fill="black")

    def read_start_input(self) -> StartInput:
        reached = {0}
        stack = [0]
        while stack:
            u = stack.pop()
            for v in range(self.n):
                if self.C[u][v] != float('+inf') and v not in reached:
                    reached.add(v)
                    stack.append(v)
        if len(reached) != self.n:
            raise ValueError("Граф должен быть связным")
        self.end_button.state(["!disabled"])
        return StartInput(self.C)

    def show_graph(self, snapshot: Snapshot) -> None:
        self.n_input.state(["disabled"])
        self.edge_input.state(["disabled"])
        self.reset_button.state(["!disabled"])
        self.create_button.state(["disabled"])
        self.add_button.state(["disabled"])
        self.init_button.state(["disabled"])
        self.next_button.state(["!disabled"])
        self.draw(snapshot.S, snapshot.T)

    def show_reset(self) -> None:
        self.n_input.state(["!disabled"])
        self.edge_input.state(["!disabled"])
        self.create_button.state(["!disabled"])
        self.add_button.state(["!disabled"])
        self.init_button.state(["!disabled"])
        self.next_button.state(["disabled"])
        self.reset_button.state(["disabled"])
        self.next_button.state(["disabled"])
        self.init_button.state(["!disabled"])
        self.table.delete(*self.table.get_children())
        self.canvas.delete("all")
        self.status.configure(text="")

    def show_labels(self, snapshot: Snapshot) -> None:
        self.status.configure(text=f"Шаг: {snapshot.i}, ticks: {snapshot.ticks}")
        self.table.delete(*self.table.get_children())

        for v in range(len(snapshot.a)):
            if(snapshot.a[v] >= 0):
                self.table.insert("", "end", values=(v, f"{snapshot.a[v]}", f"{snapshot.b[v]}"))
        self.next_button.state(["disabled"])

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message, parent=self)


__all__ = ["Window"]