
"""Tkinter-интерфейс лабораторной работы Фано."""

import tkinter as tk
from tkinter import ttk, messagebox

from ..contracts import (
    CalculationMode,
    ControlsPresentation,
    DataPresentation,
    FanoSnapshot,
    StartInput,
    StatusPresentation,
)


class FanoWindow(tk.Frame):
    def __init__(self, master):
        super().__init__(master, padx=12, pady=12)

        self._last_snapshot = None
        self._build_interface()

    def _build_interface(self):
        # Исходные данные
        input_frame = ttk.LabelFrame(
            self,
            text="Исходные символы и вероятности",
            padding=10,
        )
        input_frame.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(
            input_frame,
            text="Формат: символ, вероятность. Каждый символ с новой строки.",
        ).pack(anchor=tk.W)

        self.input_text = tk.Text(
            input_frame,
            height=5,
            font=("Consolas", 11),
            wrap=tk.NONE,
        )
        self.input_text.pack(fill=tk.X, pady=5)

        self.input_text.insert(
            "1.0",
            "A, 0.4\nB, 0.3\nC, 0.2\nD, 0.1",
        )

        # Кнопки управления
        buttons = ttk.Frame(self)
        buttons.pack(fill=tk.X, pady=(0, 8))

        self.start_button = ttk.Button(
            buttons,
            text="Построить пошагово",
        )
        self.start_button.pack(side=tk.LEFT, padx=(0, 5))

        self.next_button = ttk.Button(
            buttons,
            text="Следующий шаг",
        )
        self.next_button.pack(side=tk.LEFT, padx=5)

        self.run_button = ttk.Button(
            buttons,
            text="Выполнить до конца",
        )
        self.run_button.pack(side=tk.LEFT, padx=5)

        # Статус
        status_frame = ttk.LabelFrame(
            self,
            text="Ход алгоритма",
            padding=8,
        )
        status_frame.pack(fill=tk.X, pady=(0, 8))

        self.status_label = ttk.Label(
            status_frame,
            text="Ожидание запуска алгоритма",
            wraplength=1100,
            justify=tk.LEFT,
            font=("Arial", 10),
        )
        self.status_label.pack(fill=tk.X)

        # Текущие группы
        groups_frame = ttk.LabelFrame(
            self,
            text="Текущее разделение группы",
            padding=8,
        )
        groups_frame.pack(fill=tk.X, pady=(0, 8))

        groups_content = ttk.Frame(groups_frame)
        groups_content.pack(fill=tk.X)

        left_frame = ttk.LabelFrame(
            groups_content,
            text="Левая группа — добавляется бит 0",
            padding=8,
        )
        left_frame.pack(
            side=tk.LEFT,
            fill=tk.BOTH,
            expand=True,
            padx=(0, 5),
        )

        right_frame = ttk.LabelFrame(
            groups_content,
            text="Правая группа — добавляется бит 1",
            padding=8,
        )
        right_frame.pack(
            side=tk.LEFT,
            fill=tk.BOTH,
            expand=True,
            padx=(5, 0),
        )

        self.left_group_label = ttk.Label(
            left_frame,
            text="—",
            font=("Arial", 11, "bold"),
            foreground="#216e39",
        )
        self.left_group_label.pack(anchor=tk.W)

        self.right_group_label = ttk.Label(
            right_frame,
            text="—",
            font=("Arial", 11, "bold"),
            foreground="#2457a6",
        )
        self.right_group_label.pack(anchor=tk.W)

        # Основная область
        content = ttk.PanedWindow(
            self,
            orient=tk.HORIZONTAL,
        )
        content.pack(fill=tk.BOTH, expand=True)

        tree_frame = ttk.LabelFrame(
            content,
            text="Дерево кодирования Фано",
            padding=5,
        )

        table_frame = ttk.LabelFrame(
            content,
            text="Таблица кодов",
            padding=5,
        )

        content.add(tree_frame, weight=3)
        content.add(table_frame, weight=2)

        # Дерево
        self.canvas = tk.Canvas(
            tree_frame,
            background="white",
            highlightthickness=1,
            highlightbackground="#cccccc",
            height=350,
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.canvas.bind(
            "<Configure>",
            self._on_canvas_resize,
        )

        # Таблица
        table_container = ttk.Frame(table_frame)
        table_container.pack(fill=tk.BOTH, expand=True)

        self.table = ttk.Treeview(
            table_container,
            columns=("symbol", "probability", "code", "length"),
            show="headings",
            height=15,
        )

        self.table.heading("symbol", text="Символ")
        self.table.heading("probability", text="Вероятность")
        self.table.heading("code", text="Код")
        self.table.heading("length", text="Длина")

        self.table.column(
            "symbol",
            width=65,
            minwidth=50,
            anchor=tk.CENTER,
        )
        self.table.column(
            "probability",
            width=105,
            minwidth=85,
            anchor=tk.CENTER,
        )
        self.table.column(
            "code",
            width=100,
            minwidth=70,
            anchor=tk.CENTER,
        )
        self.table.column(
            "length",
            width=55,
            minwidth=45,
            anchor=tk.CENTER,
        )

        scrollbar = ttk.Scrollbar(
            table_container,
            orient=tk.VERTICAL,
            command=self.table.yview,
        )
        self.table.configure(yscrollcommand=scrollbar.set)

        self.table.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Средняя длина
        bottom_frame = ttk.LabelFrame(
            self,
            text="Результат",
            padding=8,
        )
        bottom_frame.pack(fill=tk.X, pady=(8, 0))

        self.average_label = ttk.Label(
            bottom_frame,
            text="Средняя длина кода: —",
            font=("Arial", 12, "bold"),
        )
        self.average_label.pack(anchor=tk.W)

    # ---------------------------------------------------------
    # Ввод данных
    # ---------------------------------------------------------

    def read_start_input(
        self,
        mode: CalculationMode,
    ) -> StartInput:
        lines = self.input_text.get(
            "1.0",
            tk.END,
        ).strip().splitlines()

        symbols = []

        for line_number, line in enumerate(lines, start=1):
            line = line.strip()

            if not line:
                continue

            if "," in line:
                parts = line.split(",", 1)
            else:
                parts = line.split()

            if len(parts) != 2:
                raise ValueError(
                    f"Ошибка в строке {line_number}: "
                    "ожидается символ и вероятность."
                )

            symbol = parts[0].strip()

            try:
                probability = float(parts[1].strip())
            except ValueError:
                raise ValueError(
                    f"Некорректная вероятность в строке {line_number}."
                )

            if not symbol:
                raise ValueError(
                    f"Не указан символ в строке {line_number}."
                )

            if probability <= 0:
                raise ValueError(
                    f"Вероятность в строке {line_number} "
                    "должна быть положительной."
                )

            symbols.append((symbol, probability))

        if not symbols:
            raise ValueError("Добавьте хотя бы один символ.")

        names = [symbol for symbol, _ in symbols]

        if len(names) != len(set(names)):
            raise ValueError("Символы не должны повторяться.")

        return StartInput(
            symbols=tuple(symbols),
            mode=mode,
        )

    # ---------------------------------------------------------
    # Отображение данных
    # ---------------------------------------------------------

    def render_data(self, presentation: DataPresentation):
        snapshot = presentation.snapshot
        self._last_snapshot = snapshot

        self.table.delete(*self.table.get_children())

        for symbol, probability, code in snapshot.symbols:
            visible_code = (
                "—" if code == "—" or not code else code
            )

            length = (
                len(code)
                if code and code != "—"
                else 0
            )

            self.table.insert(
                "",
                tk.END,
                values=(
                    symbol,
                    f"{probability:.4f}",
                    visible_code,
                    length if length else "—",
                ),
            )

        self._update_groups(snapshot)
        self._update_average(snapshot)
        self._draw_tree(snapshot)

    def render_status(self, presentation: StatusPresentation):
        self.status_label.config(
            text=presentation.text,
        )

    def render_controls(self, presentation: ControlsPresentation):
        self.start_button.config(
            state=(
                tk.NORMAL
                if presentation.init_enabled
                else tk.DISABLED
            ),
        )

        self.next_button.config(
            state=(
                tk.NORMAL
                if presentation.next_enabled
                else tk.DISABLED
            ),
        )

        self.run_button.config(
            state=(
                tk.NORMAL
                if presentation.init_enabled
                else tk.DISABLED
            ),
        )

        self.input_text.config(
            state=(
                tk.NORMAL
                if presentation.inputs_enabled
                else tk.DISABLED
            ),
        )

    # ---------------------------------------------------------
    # Отображение текущего разделения
    # ---------------------------------------------------------

    def _update_groups(self, snapshot: FanoSnapshot):
        if snapshot.split_left:
            self.left_group_label.config(
                text=", ".join(snapshot.split_left),
            )
        else:
            self.left_group_label.config(text="—")

        if snapshot.split_right:
            self.right_group_label.config(
                text=", ".join(snapshot.split_right),
            )
        else:
            self.right_group_label.config(text="—")

    # ---------------------------------------------------------
    # Средняя длина кода
    # ---------------------------------------------------------

    def _update_average(self, snapshot: FanoSnapshot):
        if not snapshot.finished:
            self.average_label.config(
                text="Средняя длина кода: вычисляется...",
            )
            return

        average = sum(
            probability * len(code)
            for _, probability, code in snapshot.symbols
            if code and code != "—"
        )

        entropy = sum(
            -probability * __import__("math").log2(probability)
            for _, probability, _ in snapshot.symbols
            if probability > 0
        )

        self.average_label.config(
            text=(
                f"Средняя длина кода: {average:.4f} бит"
                f"     Энтропия: {entropy:.4f} бит"
                f"     Избыточность: {average - entropy:.4f} бит"
            ),
        )

    # ---------------------------------------------------------
    # Перерисовка дерева при изменении размера
    # ---------------------------------------------------------

    def _on_canvas_resize(self, _event):
        if self._last_snapshot is not None:
            self._draw_tree(self._last_snapshot)

    # ---------------------------------------------------------
    # Дерево кодирования
    # ---------------------------------------------------------

    def show_error(self, error):
        messagebox.showerror(
            "Ошибка алгоритма Фано",
            str(error),
            parent=self,
        )

    def _draw_tree(self, snapshot: FanoSnapshot):
        self.canvas.delete("all")

        symbols = list(snapshot.symbols)

        if not symbols:
            self.canvas.create_text(
                250,
                100,
                text="Ожидание построения дерева",
                font=("Arial", 12),
                fill="#777777",
            )
            return

        width = max(self.canvas.winfo_width(), 450)
        height = max(self.canvas.winfo_height(), 300)

        # Не назначенные символы отображаем отдельно.
        assigned = [
            (symbol, probability, code)
            for symbol, probability, code in symbols
            if code and code != "—"
        ]

        unassigned = [
            (symbol, probability, code)
            for symbol, probability, code in symbols
            if not code or code == "—"
        ]

        if not assigned:
            self.canvas.create_text(
                width / 2,
                35,
                text="Исходная группа",
                font=("Arial", 12, "bold"),
            )

            self.canvas.create_rectangle(
                width / 2 - 100,
                65,
                width / 2 + 100,
                115,
                fill="#eaf2ff",
                outline="#4779b5",
                width=2,
            )

            self.canvas.create_text(
                width / 2,
                90,
                text=", ".join(s[0] for s in symbols),
                font=("Arial", 11, "bold"),
            )

            return

        # Создаём префиксное дерево.
        nodes = {""}

        for _, _, code in assigned:
            for depth in range(1, len(code) + 1):
                nodes.add(code[:depth])

        max_depth = max(
            (len(code) for _, _, code in assigned),
            default=1,
        )

        # Координаты листьев распределяются равномерно.
        leaf_x = {}

        for index, (symbol, probability, code) in enumerate(assigned):
            x = (
                (index + 1)
                * width
                / (len(assigned) + 1)
            )
            leaf_x.setdefault(code, []).append(x)

        def get_x(prefix):
            matching = [
                x
                for code, positions in leaf_x.items()
                if code.startswith(prefix)
                for x in positions
            ]

            if matching:
                return sum(matching) / len(matching)

            return width / 2

        top = 45
        bottom = max(height - 75, top + 100)
        y_step = (bottom - top) / max(max_depth, 1)

        positions = {}

        for prefix in sorted(
            nodes,
            key=lambda value: (len(value), value),
        ):
            depth = len(prefix)

            positions[prefix] = (
                get_x(prefix),
                top + depth * y_step,
            )

        # Рёбра дерева.
        for prefix in sorted(
            nodes,
            key=lambda value: (len(value), value),
        ):
            if not prefix:
                continue

            parent = prefix[:-1]

            if parent not in positions:
                continue

            px, py = positions[parent]
            x, y = positions[prefix]

            self.canvas.create_line(
                px,
                py + 16,
                x,
                y - 16,
                fill="#777777",
                width=2,
                arrow=tk.LAST,
            )

            self.canvas.create_text(
                (px + x) / 2 + 10,
                (py + y) / 2,
                text=prefix[-1],
                font=("Arial", 10, "bold"),
                fill="#2457a6",
            )

        # Внутренние узлы.
        for prefix in sorted(
            nodes,
            key=lambda value: (len(value), value),
        ):
            x, y = positions[prefix]

            if len(prefix) == max_depth:
                continue

            self.canvas.create_oval(
                x - 15,
                y - 15,
                x + 15,
                y + 15,
                fill="#eaf2ff",
                outline="#4779b5",
                width=2,
            )

            self.canvas.create_text(
                x,
                y,
                text="∅" if not prefix else prefix,
                font=("Arial", 8),
            )

        # Листья: если несколько символов пока имеют один код,
        # показываем их вместе, не накладывая друг на друга.
        for code, xs in leaf_x.items():
            x = sum(xs) / len(xs)
            y = top + len(code) * y_step

            matching = [
                (symbol, probability)
                for symbol, probability, item_code in assigned
                if item_code == code
            ]

            labels = [
                f"{symbol} ({probability:.3f})"
                for symbol, probability in matching
            ]

            label = "\n".join(labels)

            self.canvas.create_rectangle(
                x - 55,
                y - 19,
                x + 55,
                y + 19,
                fill="#e3f5e8",
                outline="#39834d",
                width=2,
            )

            self.canvas.create_text(
                x,
                y,
                text=label,
                font=("Arial", 9, "bold"),
            )

        # Символы, для которых код ещё не назначен.
        if unassigned:
            text = "Ещё не разделены: " + ", ".join(
                symbol for symbol, _, _ in unassigned
            )

            self.canvas.create_text(
                10,
                height - 20,
                anchor=tk.W,
                text=text,
                font=("Arial", 9),
                fill="#777777",
            )


__all__ = ["FanoWindow"]
