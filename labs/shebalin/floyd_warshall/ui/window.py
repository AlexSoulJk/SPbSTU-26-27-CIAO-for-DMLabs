"""Tkinter-представление матриц, хода сравнения и итогового маршрута."""

import tkinter as tk
from tkinter import ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import Frame, GraphInput, Matrix, Phase, Weight
from ..parsing import parse_graph

EXAMPLE = "0 4 11 ∞\n∞ 0 -2 8\n∞ ∞ 0 3\n∞ ∞ ∞ 0"
CELL_BACKGROUND = "#f6f7fa"
INPUT_CELL = "#e2eefc"
CHECKED_CELL = "#fff0cc"
CHANGED_CELL = "#d8f4e3"
CYCLE_CELL = "#fcdede"


def display_weight(value: Weight) -> str:
    return "∞" if value is None else str(value)


class MatrixGrid(ttk.Frame):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=10)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.canvas = tk.Canvas(self, highlightthickness=0, background="white")
        self.canvas.grid(sticky="nsew")
        scrollbar = ttk.Scrollbar(self, orient="horizontal", command=self.canvas.xview)
        scrollbar.grid(row=1, column=0, sticky="ew")
        self.canvas.configure(xscrollcommand=scrollbar.set)
        self.cells = tk.Frame(self.canvas, background="white")
        self.canvas.create_window(0, 0, window=self.cells, anchor="nw")
        self.cells.bind("<Configure>", self._resize)
        self.labels: dict[tuple[int, int], tk.Label] = {}

    def _resize(self, _event: tk.Event) -> None:
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def render(self, values: Matrix, highlights: dict[tuple[int, int], str], *, predecessors: bool = False) -> None:
        size = len(values)
        if size * size != len(self.labels):
            for child in self.cells.winfo_children():
                child.destroy()
            self.labels.clear()
            self.canvas.xview_moveto(0)
            for index in range(size):
                for row, col in ((0, index + 1), (index + 1, 0)):
                    tk.Label(self.cells, text=str(index + 1), width=3, background="white",
                             foreground="#4a5667").grid(row=row, column=col, padx=2, pady=2)
            for row in range(size):
                for col in range(size):
                    cell = tk.Label(self.cells, padx=8, pady=3, width=6, font=("TkFixedFont", 11),
                                    borderwidth=0, foreground="#182434")
                    cell.grid(row=row + 1, column=col + 1, padx=2, pady=2, sticky="ew")
                    self.labels[row, col] = cell
        for row, values_row in enumerate(values):
            for col, value in enumerate(values_row):
                if predecessors:
                    label = "—" if value is None else str(value + 1)
                else:
                    label = display_weight(value)
                self.labels[row, col].configure(text=label, width=max(6, len(label)),
                                                 background=highlights.get((row, col), CELL_BACKGROUND))


class FloydWindow(ttk.Frame, BaseWindow):
    def __init__(self, root: tk.Misc) -> None:
        super().__init__(root, padding=16)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(2, weight=1)
        self.frame: Frame | None = None
        self.automatic = False
        self.auto_timer: str | None = None

        ttk.Label(self, text="Алгоритм Флойда — Уоршелла", font=("TkDefaultFont", 19, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 4),
        )
        ttk.Label(self, text="Кратчайшие пути между всеми парами вершин ориентированного графа").grid(
            row=1, column=0, columnspan=2, sticky="w", pady=(0, 12),
        )

        left = ttk.LabelFrame(self, text="Матрица весов W", padding=12)
        left.grid(row=2, column=0, sticky="nsw", padx=(0, 12))
        ttk.Label(left, text="1–8 вершин. Целые веса через пробел.\nСтрока → столбец. ∞, INF или − — нет дуги.",
                  justify="left").grid(row=0, column=0, columnspan=2, sticky="w")
        self.input = tk.Text(left, width=32, height=9, wrap="none", font=("TkFixedFont", 11),
                             padx=6, pady=6, undo=True)
        self.input.insert("1.0", EXAMPLE)
        self.input.grid(row=1, column=0, columnspan=2, sticky="ew", pady=10)
        self.start_button = ttk.Button(left, text="Начать")
        self.step_button = ttk.Button(left, text="Следующий шаг")
        self.auto_button = ttk.Button(left, text="Автопоказ", command=self._toggle_auto)
        self.reset_button = ttk.Button(left, text="Сбросить")
        for index, button in enumerate((self.start_button, self.step_button, self.auto_button, self.reset_button)):
            button.grid(row=2 + index // 2, column=index % 2, sticky="ew", padx=2, pady=3)

        result = ttk.Frame(self)
        result.grid(row=2, column=1, sticky="nsew")
        result.columnconfigure(0, weight=1)
        result.rowconfigure(1, weight=1)
        self.status = ttk.Label(result, wraplength=540, justify="left")
        self.status.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        notebook = ttk.Notebook(result)
        notebook.grid(row=1, column=0, sticky="nsew")
        self.distances = MatrixGrid(notebook)
        self.predecessors = MatrixGrid(notebook)
        notebook.add(self.distances, text="Расстояния T")
        notebook.add(self.predecessors, text="Предшественники Π")
        ttk.Label(result, text="Голубой — слагаемые. Жёлтый — проверка. Зелёный — улучшение.").grid(
            row=2, column=0, sticky="w", pady=(5, 10),
        )

        route = ttk.LabelFrame(result, text="Итоговый маршрут", padding=8)
        route.grid(row=3, column=0, sticky="ew")
        route.columnconfigure(5, weight=1)
        ttk.Label(route, text="Из").grid(row=0, column=0, padx=(0, 4))
        self.route_source = ttk.Combobox(route, width=4, state="disabled")
        self.route_source.grid(row=0, column=1)
        ttk.Label(route, text="в").grid(row=0, column=2, padx=4)
        self.route_target = ttk.Combobox(route, width=4, state="disabled")
        self.route_target.grid(row=0, column=3, padx=(0, 6))
        self.route_button = ttk.Button(route, text="Показать", command=self._route)
        self.route_button.grid(row=0, column=4, sticky="w")
        self.route_summary = ttk.Label(route, wraplength=480)
        self.route_summary.grid(row=1, column=0, columnspan=6, sticky="w", pady=(4, 0))
        self.clear()

    def read_input(self) -> GraphInput:
        return parse_graph(self.input.get("1.0", "end-1c"))

    def lock_actions(self) -> None:
        self.input.configure(state="disabled")
        self.start_button.configure(state="disabled")
        self.step_button.configure(state="disabled")
        self.reset_button.configure(state="disabled")
        if not self.automatic:
            self.auto_button.configure(state="disabled")

    def clear(self) -> None:
        self._stop_auto()
        self.frame = None
        self.input.configure(state="normal")
        self.start_button.configure(state="normal")
        for button in (self.step_button, self.auto_button, self.reset_button):
            button.configure(state="disabled")
        self.distances.render((), {})
        self.predecessors.render((), {})
        self.status.configure(text="Введите матрицу и нажмите «Начать».")
        self._route_controls(0)
        self.route_summary.configure(text="Маршрут доступен после завершения вычисления.")

    def render(self, frame: Frame) -> None:
        self.frame = frame
        accents = {}
        predecessor_accents = {}
        if frame.phase is Phase.INITIAL:
            message = "Исходные матрицы готовы. На диагонали учтён путь длины 0."
        elif frame.phase is Phase.FINISHED:
            message = f"Готово. Проверено пар с учётом промежуточной вершины: {frame.checks_done}."
            self._route_controls(len(frame.distances))
            self._route()
        elif frame.phase is Phase.NEGATIVE_CYCLE and frame.cycle_vertex is not None:
            index = frame.cycle_vertex
            accents[index, index] = CYCLE_CELL
            value = display_weight(frame.distances[index][index])
            message = f"Отрицательный цикл. T[{index + 1}, {index + 1}] = {value}. Вычисление остановлено."
            self.route_summary.configure(text="Остановка по отрицательному циклу. Итоговые маршруты недоступны.")
        else:
            check = frame.check
            assert check is not None
            via, source, target = check.via, check.source, check.target
            left, right = display_weight(check.left), display_weight(check.right)
            accents[source, via] = accents[via, target] = INPUT_CELL
            accents[source, target] = CHANGED_CELL if check.changed else CHECKED_CELL
            if check.changed:
                predecessor_accents[source, target] = CHANGED_CELL
            previous, result = display_weight(check.previous), display_weight(check.result)
            formula = ("Пути через эту вершину нет." if check.left is None or check.right is None
                       else f"min({previous}, {left} + ({right})) = {result}.")
            message = (f"Проверка {frame.checks_done} из {len(frame.distances) ** 3}. "
                       f"Путь {source + 1} → {target + 1} через {via + 1}. {formula}")
        self.status.configure(text=message)
        self.distances.render(frame.distances, accents)
        self.predecessors.render(frame.predecessors, predecessor_accents, predecessors=True)
        self.reset_button.configure(state="normal")
        state = "disabled" if frame.phase.terminal else "normal"
        self.step_button.configure(state=state)
        self.auto_button.configure(state=state)
        if frame.phase.terminal:
            self._stop_auto()
        elif self.automatic:
            self._schedule_auto()

    def _route_controls(self, size: int) -> None:
        values = tuple(str(index) for index in range(1, size + 1))
        for picker, default in ((self.route_source, "1"), (self.route_target, str(size))):
            picker.configure(values=values, state="readonly" if size else "disabled")
            picker.set(default if size else "")
        self.route_button.configure(state="normal" if size else "disabled")

    def _route(self) -> None:
        if self.frame is None or self.frame.phase is not Phase.FINISHED:
            return
        source, target = int(self.route_source.get()) - 1, int(self.route_target.get()) - 1
        path = self.frame.path(source, target)
        if path is None:
            message = f"Из {source + 1} в {target + 1} пути нет."
        else:
            route = " → ".join(str(vertex + 1) for vertex in path)
            message = f"{route} · Вес {display_weight(self.frame.distances[source][target])}"
        self.route_summary.configure(text=message)

    def _toggle_auto(self) -> None:
        if self.automatic:
            self._stop_auto()
        else:
            self.automatic = True
            self.auto_button.configure(text="Пауза")
            self._schedule_auto()

    def _schedule_auto(self) -> None:
        if self.auto_timer is None:
            self.auto_timer = self.after(180, self._play_step)

    def _play_step(self) -> None:
        self.auto_timer = None
        if self.automatic:
            self.step_button.invoke()

    def _stop_auto(self) -> None:
        self.automatic = False
        if self.auto_timer is not None:
            self.after_cancel(self.auto_timer)
            self.auto_timer = None
        self.auto_button.configure(text="Автопоказ")

    def show_error(self, error: UIErrorInfo) -> None:
        self._stop_auto()
        self.status.configure(text=error.message)
