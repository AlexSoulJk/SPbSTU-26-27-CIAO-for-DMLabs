import tkinter as tk

from tkinter import ttk, messagebox

from ..contracts import (
    CalculationMode,
    StartInput,
    validate_number,
)


class BinaryWindow(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=15)

        self.number_var = tk.StringVar(value="6")

        self.mode_var = tk.StringVar(
            value="Пошаговый"
        )

        self.original_var = tk.StringVar(value="—")
        self.current_var = tk.StringVar(value="—")
        self.index_var = tk.StringVar(value="0")

        self.binary_var = tk.StringVar(value="—")

        self.status_var = tk.StringVar(
            value="Введите исходное число."
        )

        self.tick_var = tk.StringVar(
            value="Controller: 0 | View: 0 | Всего: 0"
        )

        self.current_frame = None

        self.previous_number = 0

        self.build_interface()

    def build_interface(self):
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        # ---------- Left panel ----------

        left = ttk.LabelFrame(
            self,
            text="Управление",
            padding=15,
        )

        left.grid(
            row=0,
            column=0,
            sticky="ns",
            padx=(0, 15),
        )

        ttk.Label(
            left,
            text="Исходное число N:",
        ).pack(anchor="w")

        self.number_entry = ttk.Entry(
            left,
            textvariable=self.number_var,
            width=24,
        )

        self.number_entry.pack(
            fill="x",
            pady=(5, 15),
        )

        ttk.Label(
            left,
            text="Режим работы:",
        ).pack(anchor="w")

        self.mode_box = ttk.Combobox(
            left,
            textvariable=self.mode_var,
            values=(
                "Пошаговый",
                "Автоматический",
            ),
            state="readonly",
            width=22,
        )

        self.mode_box.pack(
            fill="x",
            pady=(5, 15),
        )

        self.example_button = ttk.Button(
            left,
            text="Пример из отчёта",
            command=self.load_example,
        )

        self.example_button.pack(
            fill="x",
            pady=4,
        )

        self.init_button = ttk.Button(
            left,
            text="Запуск",
        )

        self.init_button.pack(
            fill="x",
            pady=4,
        )

        self.next_button = ttk.Button(
            left,
            text="Следующий шаг",
            state="disabled",
        )

        self.next_button.pack(
            fill="x",
            pady=4,
        )

        self.reset_button = ttk.Button(
            left,
            text="Сброс",
        )

        self.reset_button.pack(
            fill="x",
            pady=4,
        )

        # ---------- Right panel ----------

        right = ttk.Frame(self)

        right.grid(
            row=0,
            column=1,
            sticky="nsew",
        )

        right.columnconfigure(0, weight=1)
        right.rowconfigure(3, weight=1)

        ttk.Label(
            right,
            text="Построение двоичного кода числа",
            font=("Segoe UI", 19, "bold"),
        ).grid(
            row=0,
            column=0,
            sticky="w",
            pady=(0, 15),
        )

        variables = ttk.LabelFrame(
            right,
            text="Переменные модели",
            padding=12,
        )

        variables.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(0, 10),
        )

        for column, title, variable in (
            (0, "Исходное N", self.original_var),
            (1, "Текущее N", self.current_var),
            (2, "Индекс idx", self.index_var),
        ):
            variables.columnconfigure(
                column,
                weight=1,
            )

            ttk.Label(
                variables,
                text=title,
            ).grid(
                row=0,
                column=column,
            )

            ttk.Label(
                variables,
                textvariable=variable,
                font=("Segoe UI", 22, "bold"),
            ).grid(
                row=1,
                column=column,
                pady=8,
            )

        # ---------- Bits ----------

        bits_panel = ttk.LabelFrame(
            right,
            text="Массив bits",
            padding=10,
        )

        bits_panel.grid(
            row=2,
            column=0,
            sticky="ew",
            pady=(0, 10),
        )

        self.bits_canvas = tk.Canvas(
            bits_panel,
            height=100,
            background="white",
            highlightthickness=0,
        )

        self.bits_canvas.pack(
            fill="x",
            expand=True,
        )

        scroll = ttk.Scrollbar(
            bits_panel,
            orient="horizontal",
            command=self.bits_canvas.xview,
        )

        scroll.pack(fill="x")

        self.bits_canvas.configure(
            xscrollcommand=scroll.set
        )

        # ---------- Table ----------

        table_panel = ttk.LabelFrame(
            right,
            text="Последовательное деление на 2",
            padding=10,
        )

        table_panel.grid(
            row=3,
            column=0,
            sticky="nsew",
            pady=(0, 10),
        )

        columns = (
            "step",
            "number",
            "quotient",
            "remainder",
        )

        self.table = ttk.Treeview(
            table_panel,
            columns=columns,
            show="headings",
            height=8,
        )

        headings = (
            ("step", "Итерация"),
            ("number", "N"),
            ("quotient", "N div 2"),
            ("remainder", "N mod 2"),
        )

        for column, title in headings:
            self.table.heading(
                column,
                text=title,
            )

            self.table.column(
                column,
                width=100,
                anchor="center",
            )

        table_scroll = ttk.Scrollbar(
            table_panel,
            orient="vertical",
            command=self.table.yview,
        )

        self.table.configure(
            yscrollcommand=table_scroll.set
        )

        table_scroll.pack(
            side="right",
            fill="y",
        )

        self.table.pack(
            fill="both",
            expand=True,
        )

        # ---------- Result ----------

        result_panel = ttk.LabelFrame(
            right,
            text="Двоичный код",
            padding=12,
        )

        result_panel.grid(
            row=4,
            column=0,
            sticky="ew",
        )

        ttk.Label(
            result_panel,
            textvariable=self.binary_var,
            font=("Consolas", 24, "bold"),
            wraplength=650,
        ).pack()

        ttk.Label(
            right,
            textvariable=self.tick_var,
            font=("Segoe UI", 11, "bold"),
        ).grid(
            row=5,
            column=0,
            sticky="w",
            pady=(12, 4),
        )

        ttk.Label(
            right,
            textvariable=self.status_var,
            wraplength=650,
        ).grid(
            row=6,
            column=0,
            sticky="w",
        )

    def load_example(self):
        self.number_var.set("6")

    def show_error(self, message):
        messagebox.showerror(
            "Ошибка", str(message),
            parent=self.winfo_toplevel(),
        )

    def read_start_input(self):

        number = validate_number(
            self.number_var.get()
        )

        if self.mode_var.get() == "Пошаговый":
            mode = CalculationMode.STEP_BY_STEP

        else:
            mode = CalculationMode.RUN_TO_COMPLETION

        return StartInput(
            N=number,
            mode=mode,
        )


    def draw_bits(self, bits):
        self.bits_canvas.delete("all")

        if not bits:
            self.bits_canvas.create_text(
                15,
                40,
                text="Массив пуст",
                anchor="w",
                fill="#666666",
                font=("Segoe UI", 12),
            )

        for index, bit in enumerate(bits):
            x = 15 + index * 65

            is_last = index == len(bits) - 1

            color = (
                "#bfdbfe"
                if is_last
                else "#e5e7eb"
            )

            self.bits_canvas.create_text(
                x + 25,
                15,
                text=str(index),
                font=("Segoe UI", 10),
            )

            self.bits_canvas.create_rectangle(
                x,
                28,
                x + 50,
                78,
                fill=color,
                outline="#64748b",
            )

            self.bits_canvas.create_text(
                x + 25,
                53,
                text=str(bit),
                font=("Consolas", 22, "bold"),
            )

        width = max(
            500,
            30 + len(bits) * 65,
        )

        self.bits_canvas.configure(
            scrollregion=(0, 0, width, 100)
        )

        self.bits_canvas.xview_moveto(1)

    def render_initial(self, data):
        self.clear_window()

        self.original_var.set(str(data.N))
        self.current_var.set(str(data.N))

        self.previous_number = data.N

        self.status_var.set(
            "Начальное состояние."
        )

    def render_digit(self, frame):
        self.current_frame = frame

        self.current_var.set(str(frame.N))
        self.index_var.set(str(frame.idx))

        self.draw_bits(frame.bits)

        row = self.table.insert(
            "",
            "end",
            values=(
                frame.idx,
                self.previous_number,
                frame.N,
                frame.bits[-1],
            ),
        )

        self.table.see(row)

        self.previous_number = frame.N

        self.status_var.set(
            f"Получен бит {frame.bits[-1]}."
        )

    def render_result(self, frame):
        self.binary_var.set(frame.binary)

        total = (
            frame.tick_count
            + frame.view_tick_count
        )

        self.tick_var.set(
            f"Controller: {frame.tick_count} | "
            f"View: {frame.view_tick_count} | "
            f"Всего: {total}"
        )

        self.status_var.set(
            f"Выполнена итерация {frame.idx}."
        )

    def render_completion(self, result):
        self.current_var.set("0")

        self.binary_var.set(result.binary)

        self.tick_var.set(
            f"Controller: {result.tick_count} | "
            f"View: {result.view_tick_count} | "
            f"Всего: {result.total_ticks}"
        )

        self.status_var.set(
            f"Алгоритм завершён. "
            f"{result.N0} в двоичной системе: "
            f"{result.binary}."
        )

    def render_controls(self, controls):
        state = (
            "disabled"
            if controls.running
            else "normal"
        )

        self.number_entry.configure(state=state)

        self.example_button.configure(state=state)

        self.mode_box.configure(
            state="disabled"
            if controls.running
            else "readonly"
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

        completed = self.status_var.get().startswith(
            "Алгоритм завершён."
        )

        self.init_button.configure(
            state="disabled"
            if controls.running or completed
            else "normal"
        )

    def clear_window(self):
        self.current_frame = None
        self.previous_number = 0

        self.original_var.set("—")
        self.current_var.set("—")
        self.index_var.set("0")

        self.binary_var.set("—")

        self.draw_bits(())

        for item in self.table.get_children():
            self.table.delete(item)

        self.tick_var.set(
            "Controller: 0 | View: 0 | Всего: 0"
        )

        self.status_var.set(
            "Введите исходное число."
        )