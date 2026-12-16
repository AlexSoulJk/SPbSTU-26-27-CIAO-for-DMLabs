from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import (
    ControlsPresentation,
    StartInput,
    StatusPresentation,
    StirlingPhase,
    StirlingSnapshot,
    TicksPresentation,
)


def parse_stirling_input(m_text: str, n_text: str) -> StartInput:
    try:
        m = int(m_text.strip())
        n = int(n_text.strip())
    except ValueError as error:
        raise ValueError("Параметры m и n должны быть целыми числами") from error
    if m < 0 or n < 0:
        raise ValueError("Параметры m и n должны быть неотрицательными")
    if m > 25:
        raise ValueError("Для наглядной визуализации укажите m ≤ 25")
    return StartInput(m=m, n=n)


class StirlingWindow(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)

        inputs = ttk.Frame(self)
        inputs.grid(row=0, column=0, sticky="w")
        self._m_var = tk.StringVar(self, value="7")
        self._n_var = tk.StringVar(self, value="3")

        ttk.Label(inputs, text="Число элементов m:").grid(row=0, column=0, padx=(0, 4))
        self.m_entry = ttk.Entry(inputs, textvariable=self._m_var, width=6)
        self.m_entry.grid(row=0, column=1, padx=(0, 14))
        ttk.Label(inputs, text="Число блоков n:").grid(row=0, column=2, padx=(0, 4))
        self.n_entry = ttk.Entry(inputs, textvariable=self._n_var, width=6)
        self.n_entry.grid(row=0, column=3, padx=(0, 16))

        self.start_button = ttk.Button(inputs, text="Начать")
        self.start_button.grid(row=0, column=4, padx=(0, 8))
        self.next_button = ttk.Button(inputs, text="Следующий шаг", state="disabled")
        self.next_button.grid(row=0, column=5, padx=(0, 8))
        self.auto_button = ttk.Button(inputs, text="До конца", state="disabled")
        self.auto_button.grid(row=0, column=6, padx=(0, 8))
        self.reset_button = ttk.Button(inputs, text="Сброс")
        self.reset_button.grid(row=0, column=7)

        self.meta_label = ttk.Label(self)
        self.meta_label.grid(row=1, column=0, sticky="w", pady=(8, 2))

        self.status_label = ttk.Label(self, font=("TkDefaultFont", 10, "bold"))
        self.status_label.grid(row=2, column=0, sticky="w", pady=(2, 8))

        self.canvas = tk.Canvas(self, width=760, height=130, background="white", relief="solid", borderwidth=1)
        self.canvas.grid(row=3, column=0, sticky="ew", pady=(0, 8))

        self.history = ttk.Treeview(
            self,
            columns=("step", "array", "note"),
            show="headings",
            height=8,
        )
        self.history.heading("step", text="Этап")
        self.history.heading("array", text="Рабочий массив D[1..d]")
        self.history.heading("note", text="Комментарий")
        self.history.column("step", width=180, anchor="w")
        self.history.column("array", width=260, anchor="center")
        self.history.column("note", width=310, anchor="w")
        self.history.grid(row=4, column=0, sticky="ew")

        footer = ttk.Frame(self)
        footer.grid(row=5, column=0, sticky="ew", pady=(8, 0))
        footer.columnconfigure(0, weight=1)
        self.result_label = ttk.Label(footer, font=("TkDefaultFont", 11, "bold"))
        self.result_label.grid(row=0, column=0, sticky="w")
        self.ticks_label = ttk.Label(footer, font=("TkDefaultFont", 10))
        self.ticks_label.grid(row=0, column=1, sticky="e")
        self.reset()

    def reset(self) -> None:
        self.canvas.delete("all")
        for item in self.history.get_children():
            self.history.delete(item)
        self.meta_label.configure(text="Параметры d и s будут вычислены при запуске")
        self.result_label.configure(text="Ответ S(m, n): —")
        self.render_ticks(TicksPresentation(0))
        self.render_status(StatusPresentation("Введите m и n и нажмите «Начать»"))
        self.render_controls(ControlsPresentation(True, False, False))

    def read_start_input(self) -> StartInput:
        return parse_stirling_input(self._m_var.get(), self._n_var.get())

    def render_controls(self, controls: ControlsPresentation) -> None:
        input_state = "normal" if controls.start_enabled else "disabled"
        self.m_entry.configure(state=input_state)
        self.n_entry.configure(state=input_state)
        self.start_button.configure(state="normal" if controls.start_enabled else "disabled")
        self.next_button.configure(state="normal" if controls.next_enabled else "disabled")
        self.auto_button.configure(state="normal" if controls.auto_enabled else "disabled")

    def render_array(self, snapshot: StirlingSnapshot) -> None:
        self.canvas.delete("all")
        if not snapshot.values:
            self.canvas.create_text(
                380,
                65,
                text="Граничный случай — рабочий массив D не требуется",
                fill="#555",
            )
            return
        d = len(snapshot.values)
        cell_w = min(90, max(48, 700 // d))
        total_w = cell_w * d
        start_x = max(20, (760 - total_w) // 2)
        y0, y1 = 42, 92

        for idx, val in enumerate(snapshot.values, 1):
            x0 = start_x + (idx - 1) * cell_w
            x1 = x0 + cell_w - 4
            fill = "#f5f5f5"
            if snapshot.phase in (StirlingPhase.INIT, StirlingPhase.UPDATE) and idx == snapshot.j:
                fill = "#ffcc80"
            elif snapshot.phase is StirlingPhase.UPDATE and idx == snapshot.j - 1:
                fill = "#bbdefb"
            elif snapshot.phase is StirlingPhase.FINISH and idx == d:
                fill = "#c8e6c9"

            self.canvas.create_text((x0 + x1) / 2, 24, text=f"D[{idx}]", fill="#555")
            self.canvas.create_rectangle(x0, y0, x1, y1, fill=fill, outline="#333", width=1.5)
            self.canvas.create_text((x0 + x1) / 2, (y0 + y1) / 2, text=str(val), font=("Consolas", 11, "bold"))

    def render_info(self, snapshot: StirlingSnapshot) -> None:
        if snapshot.d > 0:
            mode = "диагональный (d = n)" if snapshot.d == snapshot.n else "столбцовый (d = m − n + 1 < n)"
            self.meta_label.configure(
                text=f"m = {snapshot.m}, n = {snapshot.n}  |  d = {snapshot.d}, s = {snapshot.s}  |  режим: {mode}"
            )
        else:
            self.meta_label.configure(text=f"m = {snapshot.m}, n = {snapshot.n}  |  сработала граничная проверка")

        arr_str = "[" + ", ".join(str(v) for v in snapshot.values) + "]" if snapshot.values else "—"
        if snapshot.phase is StirlingPhase.INIT and snapshot.j == snapshot.d:
            self.history.insert("", "end", values=("Инициализация (i = 1)", arr_str, "Заполнение единицами"))
        elif snapshot.phase is StirlingPhase.OUTER:
            self.history.insert("", "end", values=(f"После прохода i = {snapshot.i - 1}", arr_str, "Слой пересчитан"))
        elif snapshot.phase is StirlingPhase.FINISH:
            self.result_label.configure(text=f"Ответ S({snapshot.m}, {snapshot.n}) = {snapshot.result}")
            if not snapshot.values:
                self.history.insert("", "end", values=("Граничный случай", "—", f"Ответ = {snapshot.result}"))

    def render_status(self, status: StatusPresentation) -> None:
        self.status_label.configure(text=status.text)

    def render_ticks(self, ticks: TicksPresentation) -> None:
        self.ticks_label.configure(text=f"Вычислительные тики: {ticks.ticks}")

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message)
