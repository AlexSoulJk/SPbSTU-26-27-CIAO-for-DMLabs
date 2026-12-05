"""Tkinter-only Window. Receives typed presentation; never accesses CIAO Runtime."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox

from ciao.visualization.ui import BaseWindow, UIErrorInfo

from ..contracts import Matrix, MatrixPresentation, RunMode, StartInput, parse_matrix


class WarshallWindow(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)
        self._mode = tk.StringVar(value=RunMode.STEP.value)
        self._running_mode = RunMode.STEP
        self._frame_ms = tk.IntVar(value=230)
        ttk.Label(self, text="Алгоритм Уоршалла — CIAO", font=("TkDefaultFont", 18, "bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 10)
        )
        input_box = ttk.LabelFrame(self, text="Исходная матрица R", padding=8)
        input_box.grid(row=1, column=0, sticky="ew")
        self.input = tk.Text(input_box, width=28, height=5, font=("TkFixedFont", 12))
        self.input.pack(side="left", padx=(0, 12))
        self.input.insert("1.0", "0 1 0\n0 0 1\n0 0 0")
        controls = ttk.Frame(input_box)
        controls.pack(side="left", fill="x", expand=True)
        ttk.Radiobutton(controls, text="Пошагово", value=RunMode.STEP.value,
                        variable=self._mode).pack(anchor="w")
        ttk.Radiobutton(controls, text="Автоматически", value=RunMode.AUTOMATIC.value,
                        variable=self._mode).pack(anchor="w")
        self.start_button = ttk.Button(controls, text="Применить / построить")
        self.start_button.pack(fill="x", pady=(8, 4))
        self.next_button = ttk.Button(controls, text="Шаг ▶")
        self.next_button.pack(fill="x")
        ttk.Label(controls, text="Задержка автопоказа, мс").pack(anchor="w", pady=(8, 0))
        tk.Scale(controls, from_=80, to=900, resolution=20,
                 orient="horizontal", showvalue=True,
                 variable=self._frame_ms, length=230).pack(fill="x")
        self.next_button.state(["disabled"])
        self.metrics = ttk.Label(self, text="Введите матрицу и нажмите «Построить»")
        self.metrics.grid(row=2, column=0, sticky="w", pady=(10, 4))
        grids = ttk.Frame(self)
        grids.grid(row=3, column=0, sticky="nsew")
        self.rowconfigure(3, weight=1)
        for i in (0, 1):
            grids.columnconfigure(i, weight=1)
        grids.rowconfigure(0, weight=1)
        self.original = self._matrix_canvas(grids, "Матрица R", 0)
        self.closure = self._matrix_canvas(grids, "Текущая матрица T", 1)
        self.status = ttk.Label(self, text="Состояния Controller и View исполняются CIAO Runtime")
        self.status.grid(row=4, column=0, sticky="w", pady=(8, 0))

    @staticmethod
    def _matrix_canvas(master: ttk.Frame, title: str, column: int) -> tk.Canvas:
        panel = ttk.LabelFrame(master, text=title, padding=5)
        panel.grid(row=0, column=column, sticky="nsew", padx=4)
        canvas = tk.Canvas(panel, width=340, height=340, background="white", highlightthickness=0)
        canvas.pack(fill="both", expand=True)
        return canvas

    def read_start_input(self) -> StartInput:
        # Сначала валидация: при ошибке ввода кнопки не должны блокироваться.
        request = StartInput(parse_matrix(self.input.get("1.0", "end")), RunMode(self._mode.get()))
        self._running_mode = request.mode
        # Сразу блокируем повторный start, не дожидаясь первого кадра.
        self.start_button.state(["disabled"])
        self.next_button.state(["disabled"])
        return request

    def frame_delay_ms(self) -> int:
        """В автоматическом режиме кадр должен быть видим до следующего tick."""
        return self._frame_ms.get() if self._running_mode is RunMode.AUTOMATIC else 0

    @staticmethod
    def _render_matrix(canvas: tk.Canvas, values: Matrix, *, original: Matrix,
                       current_cell: tuple[int, int] | None = None) -> None:
        canvas.delete("all")
        n = len(values)
        side = 285
        step = side / n
        ox = 28
        oy = 28
        for row in range(n):
            canvas.create_text(ox - 13, oy + (row + .5) * step, text=str(row + 1), fill="#334155")
            canvas.create_text(ox + (row + .5) * step, oy - 12, text=str(row + 1), fill="#334155")
            for col in range(n):
                value = values[row][col]
                fill = "#2563eb" if value else "#e2e8f0"
                if value and not original[row][col]:
                    fill = "#15803d"
                border = "#d97706" if current_cell == (row + 1, col + 1) else "white"
                canvas.create_rectangle(ox + col * step, oy + row * step,
                                        ox + (col + 1) * step, oy + (row + 1) * step,
                                        fill=fill, outline=border,
                                        width=3 if current_cell == (row + 1, col + 1) else 1)
                canvas.create_text(ox + (col + .5) * step, oy + (row + .5) * step,
                                   text=str(value), fill="white" if value else "#172338",
                                   font=("TkDefaultFont", 14, "bold"))

    def render_data(self, presentation: MatrixPresentation) -> None:
        self._render_matrix(self.original, presentation.original, original=presentation.original)
        cell = None
        if presentation.row is not None and presentation.column is not None:
            cell = presentation.row, presentation.column
        self._render_matrix(self.closure, presentation.closure,
                            original=presentation.original, current_cell=cell)
        n = len(presentation.original)
        self.metrics.configure(
            text=f"Проверено: {presentation.checked}/{n ** 3}  ·  "
                 f"Новых пар: {presentation.added}  ·  "
                 f"tick Controller: {presentation.controller_ticks}  ·  "
                 f"tick View: {presentation.view_ticks}"
        )
        self.status.configure(text="Транзитивное замыкание построено" if presentation.finished
                              else "Шаг выполнен — матрица обновлена")
        # Здесь НЕЛЬЗЯ разрешать нажатия: финальный кадр уже отображён,
        # но событие draw_completed ещё может ожидать обработки Runtime.
        self.start_button.state(["disabled"])
        self.next_button.state(["disabled"])

    def allow_restart(self) -> None:
        """Вызвано View после подтверждённого перехода Controller в completed."""
        self.start_button.state(["!disabled"])

    def allow_step(self) -> None:
        """Вызвано View после подтверждённого перехода Controller в paused."""
        self.next_button.state(["!disabled"])

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message, parent=self)
