# -*- coding: cp1251 -*-

from __future__ import annotations

import math
import random
import tkinter as tk

from tkinter import ttk, messagebox

from ..contracts import (
    CalculationMode,
    StartInput,
    DataPresentation,
    ControlsPresentation,
    StatusPresentation,
)

from ..headless_run import (
    example_graph,
    validate_matrix,
)


class IndependentSetWindow(tk.Frame):

    def __init__(self, master):

        super().__init__(master)

        self.last_data = None

        self.create_interface()
        self.load_example()

    def create_interface(self):

        content = tk.Frame(self)
        content.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10,
        )

        # Input panel

        left = tk.Frame(content)
        left.pack(
            side="left",
            fill="y",
            padx=(0, 10),
        )

        tk.Label(
            left,
            text="Количество вершин:",
        ).pack(anchor="w")

        self.vertex_count = tk.StringVar(value="4")

        self.count_entry = tk.Entry(
            left,
            textvariable=self.vertex_count,
            width=25,
        )

        self.count_entry.pack(
            fill="x",
            pady=5,
        )

        tk.Label(
            left,
            text="Матрица смежности:",
        ).pack(anchor="w")

        self.matrix_input = tk.Text(
            left,
            width=25,
            height=15,
            font=("Consolas", 11),
        )

        self.matrix_input.pack(pady=5)

        self.example_button = tk.Button(
            left,
            text="Пример G1",
            command=self.load_example,
        )

        self.example_button.pack(
            fill="x",
            pady=3,
        )

        self.random_button = tk.Button(
            left,
            text="Случайный граф",
            command=self.random_graph,
        )

        self.random_button.pack(
            fill="x",
            pady=3,
        )

        tk.Label(
            left,
            text="Режим:",
        ).pack(
            anchor="w",
            pady=(10, 0),
        )

        self.mode = ttk.Combobox(
            left,
            values=(
                "Пошаговый",
                "Автоматический",
            ),
            state="readonly",
        )

        self.mode.current(0)

        self.mode.pack(
            fill="x",
            pady=5,
        )

        # Graph panel

        right = tk.Frame(content)

        right.pack(
            side="left",
            fill="both",
            expand=True,
        )

        self.canvas = tk.Canvas(
            right,
            bg="white",
            highlightthickness=1,
            highlightbackground="gray",
        )

        self.canvas.pack(
            fill="both",
            expand=True,
        )

        self.canvas.bind(
            "<Configure>",
            self.on_resize,
        )

        legend = tk.Frame(right)
        legend.pack(pady=5)

        tk.Label(
            legend,
            text="Синий - в X",
            fg="#2563eb",
        ).pack(side="left", padx=5)

        tk.Label(
            legend,
            text="Желтый - сосед",
            fg="#a16207",
        ).pack(side="left", padx=5)

        tk.Label(
            legend,
            text="Серый - удаленная",
            fg="gray",
        ).pack(side="left", padx=5)

        self.degrees_label = tk.Label(
            right,
            font=("Consolas", 10),
            justify="left",
        )

        self.degrees_label.pack(pady=5)

        # Result

        self.info = tk.Label(
            self,
            font=("Arial", 11, "bold"),
        )

        self.info.pack(pady=5)

        self.status = tk.Label(
            self,
            text="Введите граф и нажмите Начать.",
            font=("Arial", 10),
            wraplength=800,
        )

        self.status.pack(pady=5)

        # Controls

        controls = tk.Frame(self)
        controls.pack(pady=10)

        self.init_button = tk.Button(
            controls,
            text="Начать",
            width=12,
        )

        self.init_button.pack(
            side="left",
            padx=5,
        )

        self.next_button = tk.Button(
            controls,
            text="Далее",
            width=12,
            state="disabled",
        )

        self.next_button.pack(
            side="left",
            padx=5,
        )

        self.reset_button = tk.Button(
            controls,
            text="Сброс",
            width=12,
            state="disabled",
        )

        self.reset_button.pack(
            side="left",
            padx=5,
        )

    # Input

    def get_vertex_count(self):

        p = int(self.vertex_count.get())

        if not 1 <= p <= 20:
            raise ValueError(
                "Количество вершин: от 1 до 20."
            )

        return p

    def set_matrix(self, matrix):

        self.vertex_count.set(
            str(len(matrix))
        )

        self.matrix_input.delete(
            "1.0",
            tk.END,
        )

        text = "\n".join(
            " ".join(map(str, row))
            for row in matrix
        )

        self.matrix_input.insert(
            "1.0",
            text,
        )

    def load_example(self):

        self.set_matrix(
            example_graph()
        )

    def random_graph(self):

        try:

            p = self.get_vertex_count()

            matrix = [
                [0] * p
                for _ in range(p)
            ]

            for i in range(p):
                for j in range(i + 1, p):

                    value = random.randint(0, 1)

                    matrix[i][j] = value
                    matrix[j][i] = value

            self.set_matrix(matrix)

        except ValueError as error:

            messagebox.showerror(
                "Ошибка",
                str(error),
            )

    def read_start_input(self) -> StartInput:

        try:

            p = self.get_vertex_count()

            text = self.matrix_input.get(
                "1.0",
                tk.END,
            ).strip()

            matrix = tuple(
                tuple(map(int, line.split()))
                for line in text.splitlines()
                if line.strip()
            )

            if len(matrix) != p:
                raise ValueError(
                    "Размер матрицы не соответствует "
                    "количеству вершин."
                )

            validate_matrix(matrix)

            if self.mode.current() == 0:

                mode = CalculationMode.STEP_BY_STEP

            else:

                mode = CalculationMode.RUN_TO_COMPLETION

            return StartInput(
                p=p,
                A=matrix,
                mode=mode,
            )

        except ValueError as error:

            messagebox.showerror(
                "Ошибка",
                str(error),
            )

            raise

    # Drawing

    def on_resize(self, event):

        if self.last_data is not None:

            self.render_graph(
                self.last_data
            )

    def render_graph(
        self,
        presentation: DataPresentation,
    ):

        self.last_data = presentation

        self.canvas.delete("all")

        A = presentation.A
        L = presentation.L
        X = presentation.X

        u = presentation.u
        res = presentation.res

        p = len(A) - 1

        if p <= 0:
            return

        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()

        cx = width / 2
        cy = height / 2

        radius = max(
            10,
            min(width, height) / 2 - 40,
        )

        r = min(
            20,
            max(
                8,
                radius
                * math.sin(math.pi / max(p, 2))
                * 0.7,
            ),
        )

        positions = {}

        for i in range(1, p + 1):

            angle = (
                -math.pi / 2
                + 2 * math.pi * (i - 1) / p
            )

            if p == 1:

                positions[i] = (cx, cy)

            else:

                positions[i] = (
                    cx + radius * math.cos(angle),
                    cy + radius * math.sin(angle),
                )

        # Edges

        for i in range(1, p + 1):
            for j in range(i + 1, p + 1):

                if A[i][j] != 1:
                    continue

                x1, y1 = positions[i]
                x2, y2 = positions[j]

                if L[i] and L[j]:

                    color = "black"
                    dash = ()

                else:

                    color = "lightgray"
                    dash = (4, 4)

                self.canvas.create_line(
                    x1, y1,
                    x2, y2,
                    fill=color,
                    width=2,
                    dash=dash,
                )

        # Vertices

        for i in range(1, p + 1):

            x, y = positions[i]

            color = "white"
            outline = "black"
            dash = ()

            if X[i]:

                color = "#93c5fd"
                outline = "#2563eb"

            elif not L[i]:

                color = "#e2e8f0"
                outline = "gray"
                dash = (4, 3)

            elif res == 1 and u and A[u][i]:

                color = "#fde68a"

            if res == 1 and u == i:

                self.canvas.create_oval(
                    x - r - 4,
                    y - r - 4,
                    x + r + 4,
                    y + r + 4,
                    outline="#2563eb",
                    width=2,
                )

            self.canvas.create_oval(
                x - r,
                y - r,
                x + r,
                y + r,
                fill=color,
                outline=outline,
                width=2,
                dash=dash,
            )

            self.canvas.create_text(
                x,
                y,
                text=str(i),
                font=("Arial", 10, "bold"),
            )

        result = [
            str(i)
            for i in range(1, p + 1)
            if X[i]
        ]

        result_text = (
            "{" + ", ".join(result) + "}"
        )

        self.info.config(
            text=(
                f"X = {result_text}    "
                f"|X| = {presentation.s}    "
                f"tick = {presentation.tick_count}    "
                f"tick с View = "
                f"{presentation.view_tick_count}"
            )
        )

    def render_degrees(
        self,
        presentation: DataPresentation,
    ):

        p = len(presentation.L) - 1

        vertices = "Вершина: " + " ".join(
            f"{i:>2}"
            for i in range(1, p + 1)
        )

        degrees = "Степень: " + " ".join(
            f"{presentation.D[i]:>2}"
            if presentation.L[i]
            else " -"
            for i in range(1, p + 1)
        )

        self.degrees_label.config(
            text=vertices + "\n" + degrees,
        )

    def render_status(
        self,
        presentation: StatusPresentation,
    ):

        self.status.config(
            text=presentation.text,
        )

    def render_controls(
        self,
        presentation: ControlsPresentation,
    ):

        input_state = (
            "normal"
            if presentation.show_init
            else "disabled"
        )

        self.init_button.config(
            state=input_state,
        )

        self.count_entry.config(
            state=input_state,
        )

        self.matrix_input.config(
            state=input_state,
        )

        self.example_button.config(
            state=input_state,
        )

        self.random_button.config(
            state=input_state,
        )

        self.mode.config(
            state=(
                "readonly"
                if presentation.mode_enabled
                else "disabled"
            ),
        )

        self.next_button.config(
            state=(
                "normal"
                if presentation.show_next
                and presentation.next_enabled
                else "disabled"
            ),
        )

        self.reset_button.config(
            state=(
                "normal"
                if presentation.show_reset
                else "disabled"
            ),
        )

        if presentation.show_init:

            self.last_data = None

            self.canvas.delete("all")

            self.degrees_label.config(text="")
            self.info.config(text="")


__all__ = ["IndependentSetWindow"]
