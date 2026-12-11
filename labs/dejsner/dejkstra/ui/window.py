import math
import random
import tkinter as tk

from tkinter import ttk, messagebox

from ..contracts import (
    INF,
    StartInput,
    Controls,
    CalculationMode,
    validate_matrix,
    format_weight,
    example_graph,
)


class DijkstraWindow(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=12)

        self.p_var = tk.IntVar(value=5)
        self.s_var = tk.IntVar(value=1)

        self.mode_var = tk.StringVar(
            value="Пошаговый"
        )

        self.directed_var = tk.BooleanVar(
            value=False
        )

        self.status_var = tk.StringVar(
            value="Введите данные графа."
        )

        self.result_var = tk.StringVar(
            value="Результат отсутствует."
        )

        self.tick_var = tk.StringVar(
            value="Controller: 0 | View: 0 | Всего: 0"
        )

        self.current_frame = None

        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        self.build_controls()
        self.build_visualization()

        self.load_example()

        self.render_controls(
            Controls(False, False)
        )

    def build_controls(self):
        left = ttk.LabelFrame(
            self,
            text="Исходные данные",
            padding=10,
        )

        left.grid(
            row=0,
            column=0,
            sticky="ns",
            padx=(0, 12),
        )

        ttk.Label(
            left,
            text="Количество вершин",
        ).pack(anchor="w")

        self.p_spin = ttk.Spinbox(
            left,
            from_=1,
            to=12,
            textvariable=self.p_var,
            width=12,
        )

        self.p_spin.pack(
            fill="x",
            pady=(3, 10),
        )

        ttk.Label(
            left,
            text="Исходная вершина s",
        ).pack(anchor="w")

        self.s_spin = ttk.Spinbox(
            left,
            from_=1,
            to=12,
            textvariable=self.s_var,
            width=12,
        )

        self.s_spin.pack(
            fill="x",
            pady=(3, 10),
        )

        ttk.Label(
            left,
            text="Матрица весов W",
        ).pack(anchor="w")

        self.matrix_text = tk.Text(
            left,
            width=30,
            height=14,
            font=("Consolas", 11),
        )

        self.matrix_text.pack(
            fill="both",
            pady=5,
        )

        ttk.Label(
            left,
            text="inf — отсутствие дуги",
        ).pack(anchor="w")

        self.directed_check = ttk.Checkbutton(
            left,
            text="Ориентированный граф",
            variable=self.directed_var,
        )

        self.directed_check.pack(
            anchor="w",
            pady=5,
        )

        self.example_button = ttk.Button(
            left,
            text="Пример из отчёта",
            command=self.load_example,
        )

        self.example_button.pack(
            fill="x",
            pady=3,
        )

        self.random_button = ttk.Button(
            left,
            text="Случайный граф",
            command=self.random_graph,
        )

        self.random_button.pack(
            fill="x",
            pady=3,
        )

        ttk.Label(
            left,
            text="Режим выполнения",
        ).pack(
            anchor="w",
            pady=(12, 3),
        )

        self.mode_box = ttk.Combobox(
            left,
            values=(
                "Пошаговый",
                "Автоматический",
            ),
            textvariable=self.mode_var,
            state="readonly",
        )

        self.mode_box.pack(fill="x")

        self.init_button = ttk.Button(
            left,
            text="Запустить",
        )

        self.init_button.pack(
            fill="x",
            pady=(15, 3),
        )

        self.next_button = ttk.Button(
            left,
            text="Следующий шаг",
        )

        self.next_button.pack(
            fill="x",
            pady=3,
        )

        self.reset_button = ttk.Button(
            left,
            text="Сброс",
        )

        self.reset_button.pack(
            fill="x",
            pady=3,
        )

    def build_visualization(self):
        right = ttk.Frame(self)

        right.grid(
            row=0,
            column=1,
            sticky="nsew",
        )

        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(
            right,
            width=700,
            height=440,
            background="white",
            highlightthickness=1,
            highlightbackground="#cccccc",
        )

        self.canvas.grid(
            row=0,
            column=0,
            sticky="nsew",
        )

        self.canvas.bind(
            "<Configure>",
            self.resize_graph,
        )

        legend = ttk.Frame(right)

        legend.grid(
            row=1,
            column=0,
            sticky="w",
            pady=8,
        )

        for color, text in (
            ("#ffffff", "Не обработана"),
            ("#facc15", "Текущая"),
            ("#60a5fa", "Обработана"),
        ):
            marker = tk.Label(
                legend,
                background=color,
                width=2,
                relief="solid",
                borderwidth=1,
            )

            marker.pack(
                side="left",
                padx=(8, 4),
            )

            ttk.Label(
                legend,
                text=text,
            ).pack(side="left")

        self.table_frame = ttk.LabelFrame(
            right,
            text="Таблица состояний",
            padding=8,
        )

        self.table_frame.grid(
            row=2,
            column=0,
            sticky="ew",
            pady=5,
        )

        ttk.Label(
            right,
            textvariable=self.result_var,
            wraplength=680,
        ).grid(
            row=3,
            column=0,
            sticky="w",
            pady=5,
        )

        ttk.Label(
            right,
            textvariable=self.tick_var,
        ).grid(
            row=4,
            column=0,
            sticky="w",
            pady=5,
        )

        ttk.Label(
            right,
            textvariable=self.status_var,
        ).grid(
            row=5,
            column=0,
            sticky="w",
            pady=5,
        )

    def write_matrix(self, matrix):
        self.matrix_text.delete(
            "1.0",
            tk.END,
        )

        text = "\n".join(
            " ".join(
                "inf" if value == INF
                else f"{value:g}"
                for value in row
            )
            for row in matrix
        )

        self.matrix_text.insert(
            "1.0",
            text,
        )

    def load_example(self):
        self.p_var.set(5)
        self.s_var.set(1)
        self.directed_var.set(False)

        self.write_matrix(
            example_graph()
        )

    def random_graph(self):
        try:
            p = self.p_var.get()

            if not 1 <= p <= 12:
                raise ValueError(
                    "Количество вершин: от 1 до 12."
                )

            matrix = [
                [INF] * p
                for _ in range(p)
            ]

            directed = self.directed_var.get()

            for i in range(p):
                for j in range(p):
                    if i == j:
                        continue

                    if not directed and j < i:
                        continue

                    if random.random() < 0.45:
                        weight = random.randint(0, 15)

                        matrix[i][j] = weight

                        if not directed:
                            matrix[j][i] = weight

            self.write_matrix(matrix)

        except (ValueError, tk.TclError) as error:
            messagebox.showerror(
                "Ошибка",
                str(error),
            )

     def show_error(self, error):
         messagebox.showerror(
             error.title, 
             error.message, 
             parent=self.winfo_toplevel(),
         )

    def read_start_input(self):
        p = self.p_var.get()
        s = self.s_var.get()

        if not 1 <= p <= 12:
            raise ValueError(
                "Количество вершин: от 1 до 12."
            )

        text = self.matrix_text.get(
            "1.0",
            tk.END,
        ).strip()

        matrix = []

        for line in text.splitlines():
            row = []

            for token in line.split():
                token = token.lower()

                if token in (
                    "inf",
                    "infinity",
                    "∞",
                    "-",
                ):
                    row.append(INF)
                else:
                    row.append(float(token))

            matrix.append(row)

        if len(matrix) != p:
            raise ValueError(
                "Размер матрицы не соответствует p."
            )

        matrix = validate_matrix(matrix, s)

        if self.mode_var.get() == "Пошаговый":
            mode = CalculationMode.STEP_BY_STEP
        else:
            mode = CalculationMode.RUN_TO_COMPLETION

        return StartInput(
            matrix,
            s,
            mode,
        )

    def resize_graph(self, event):
        if self.current_frame is not None:
            self.render_graph(
                self.current_frame
            )

    def render_graph(self, frame):
        self.current_frame = frame

        self.canvas.delete("all")

        width = max(
            self.canvas.winfo_width(),
            400,
        )

        height = max(
            self.canvas.winfo_height(),
            300,
        )

        cx = width / 2
        cy = height / 2

        radius = min(width, height) * 0.36

        node_radius = 20

        positions = {}

        for i in range(frame.p):
            angle = (
                2 * math.pi * i / frame.p
                - math.pi / 2
            )

            positions[i] = (
                cx + radius * math.cos(angle),
                cy + radius * math.sin(angle),
            )

        if frame.p == 1:
            positions[0] = (cx, cy)

        directed = any(
            frame.W[i][j] != frame.W[j][i]
            for i in range(frame.p)
            for j in range(frame.p)
        )

        for i in range(frame.p):
            for j in range(frame.p):
                weight = frame.W[i][j]

                if i == j or weight == INF:
                    continue

                if not directed and j < i:
                    continue

                x1, y1 = positions[i]
                x2, y2 = positions[j]

                dx = x2 - x1
                dy = y2 - y1

                length = math.hypot(dx, dy)

                ux = dx / length
                uy = dy / length

                offset = 0

                if (
                    directed
                    and frame.W[j][i] != INF
                ):
                    offset = 8

                x1 -= uy * offset
                y1 += ux * offset

                x2 -= uy * offset
                y2 += ux * offset

                selected = (
                    frame.Pi[j] == i + 1
                    or (
                        not directed
                        and frame.Pi[i] == j + 1
                    )
                )

                color = (
                    "#2563eb"
                    if selected
                    else "#9ca3af"
                )

                self.canvas.create_line(
                    x1 + ux * node_radius,
                    y1 + uy * node_radius,
                    x2 - ux * node_radius,
                    y2 - uy * node_radius,
                    fill=color,
                    width=3 if selected else 2,
                    arrow=tk.LAST if directed else tk.NONE,
                )

                mx = (x1 + x2) / 2 - uy * 12
                my = (y1 + y2) / 2 + ux * 12

                self.canvas.create_text(
                    mx,
                    my,
                    text=format_weight(weight),
                    font=("Arial", 11, "bold"),
                    fill="#111827",
                )

        for i in range(frame.p):
            x, y = positions[i]

            if frame.u == i + 1:
                color = "#facc15"
            elif frame.inQ[i] == 0:
                color = "#60a5fa"
            else:
                color = "#ffffff"

            self.canvas.create_oval(
                x - node_radius,
                y - node_radius,
                x + node_radius,
                y + node_radius,
                fill=color,
                outline="#334155",
                width=2,
            )

            self.canvas.create_text(
                x,
                y,
                text=str(i + 1),
                font=("Arial", 12, "bold"),
            )

            if i + 1 == frame.s:
                self.canvas.create_text(
                    x,
                    y - 32,
                    text="s",
                    fill="#2563eb",
                    font=("Arial", 11, "bold"),
                )

    def render_table(self, frame):
        for widget in self.table_frame.winfo_children():
            widget.destroy()

        rows = (
            (
                "Вершина",
                tuple(range(1, frame.p + 1)),
            ),
            (
                "T",
                tuple(
                    format_weight(x)
                    for x in frame.T
                ),
            ),
            ("Pi", frame.Pi),
            ("inQ", frame.inQ),
        )

        for i, (name, values) in enumerate(rows):
            ttk.Label(
                self.table_frame,
                text=name,
                width=10,
            ).grid(
                row=i,
                column=0,
                padx=2,
                pady=3,
            )

            for j, value in enumerate(values):
                label = tk.Label(
                    self.table_frame,
                    text=str(value),
                    width=5,
                    relief="solid",
                    borderwidth=1,
                    background="#f8fafc",
                )

                label.grid(
                    row=i,
                    column=j + 1,
                    padx=1,
                    pady=1,
                )

        distances = ", ".join(
            format_weight(x)
            for x in frame.T
        )

        queue = ", ".join(
            str(i + 1)
            for i, value in enumerate(frame.inQ)
            if value == 1
        )

        self.result_var.set(
            f"T = ({distances})\n"
            f"Pi = {frame.Pi}\n"
            f"Q = {{{queue}}}"
        )

        total = (
            frame.tick_count
            + frame.view_tick_count
        )

        self.tick_var.set(
            f"Controller: {frame.tick_count} | "
            f"View: {frame.view_tick_count} | "
            f"Всего: {total}"
        )

    def render_controls(self, controls):
        self.init_button.configure(
            state="disabled"
            if controls.running
            else "normal"
        )

        self.reset_button.configure(
            state="normal"
            if not controls.running or controls.next_enabled
            else "disabled"
        )

        self.next_button.configure(
            state="normal"
            if controls.next_enabled
            else "disabled"
        )

        state = (
            "disabled"
            if controls.running
            else "normal"
        )

        for widget in (
            self.p_spin,
            self.s_spin,
            self.matrix_text,
            self.example_button,
            self.random_button,
            self.directed_check,
        ):
            widget.configure(state=state)

        self.mode_box.configure(
            state="disabled"
            if controls.running
            else "readonly"
        )

    def render_status(self, status):
        message = status.message

        self.status_var.set(message)

        if message.startswith("Алгоритм завершён."):
            self.tick_var.set(
                message.split(". ", 1)[1]
            )

            self.init_button.configure(
                state="disabled"
            )

    def clear_window(self):
        self.current_frame = None

        self.canvas.delete("all")

        for widget in self.table_frame.winfo_children():
            widget.destroy()

        self.result_var.set(
            "Результат отсутствует."
        )

        self.tick_var.set(
            "Controller: 0 | View: 0 | Всего: 0"
        )
