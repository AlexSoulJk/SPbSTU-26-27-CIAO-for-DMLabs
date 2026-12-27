from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import ApplyCommand, ShowStepCommand, StartPayload, StatusCommand

def _parse_strictly_increasing(raw: str, name: str) -> tuple[int, ...]:
    tokens = raw.replace(",", " ").split()
    if not tokens:
        raise ValueError(f"Массив {name}: введите хотя бы одно целое число.")
    values: list[int] = []
    for tok in tokens:
        try:
            values.append(int(tok))
        except ValueError as exc:
            raise ValueError(f"Массив {name}: «{tok}» — не целое число.") from exc

    for prev, curr in zip(values, values[1:]):
        if curr == prev:
            raise ValueError(f"Массив {name}: найден дубликат {curr} (нужны элементы без повторов).")
        if curr < prev:
            raise ValueError(f"Массив {name}: нарушен порядок возрастания ({prev} после {curr}).")
    return tuple(values)

class SetDifferenceWindow(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=14)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)

        self._step_num: int = 0
        self._compute_steps: int = 0
        self._result: list[int] = []
        self._is_running: bool = False
        self._auto_running: bool = False
        self._after_id: str | None = None
        self._on_step_cb: Callable[[], None] | None = None

        input_frame = ttk.Frame(self)
        input_frame.grid(row=0, column=0, sticky="ew")
        input_frame.columnconfigure(1, weight=1)
        input_frame.columnconfigure(3, weight=1)

        ttk.Label(input_frame, text="A:").grid(row=0, column=0, sticky="w")
        self.a_var = tk.StringVar(master=self, value="1, 3, 5, 7, 9")
        self.a_entry = ttk.Entry(input_frame, textvariable=self.a_var, font=("Consolas", 11))
        self.a_entry.grid(row=0, column=1, padx=(6, 12), sticky="ew")

        ttk.Label(input_frame, text="B:").grid(row=0, column=2, sticky="w")
        self.b_var = tk.StringVar(master=self, value="2, 3, 6, 9")
        self.b_entry = ttk.Entry(input_frame, textvariable=self.b_var, font=("Consolas", 11))
        self.b_entry.grid(row=0, column=3, padx=(6, 12), sticky="ew")

        self.start_btn = ttk.Button(input_frame, text="Старт")
        self.start_btn.grid(row=0, column=4, padx=(0, 6))

        self.step_btn = ttk.Button(input_frame, text="Шаг", state="disabled")
        self.step_btn.grid(row=0, column=5, padx=(0, 6))

        self.run_to_end_btn = ttk.Button(
            input_frame,
            text="До конца",
            state="disabled",
            command=self.start_auto,
        )
        self.run_to_end_btn.grid(row=0, column=6, padx=(0, 6))

        self.reset_btn = ttk.Button(input_frame, text="Сброс", command=self.reset_to_input)
        self.reset_btn.grid(row=0, column=7)

        info_frame = ttk.LabelFrame(self, text="Состояние", padding=8)
        info_frame.grid(row=1, column=0, pady=(12, 6), sticky="ew")
        info_frame.columnconfigure(1, weight=1)

        self.status_label = ttk.Label(
            info_frame,
            text="Введите отсортированные массивы без дублей и нажмите «Старт»",
            font=("Consolas", 10, "bold"),
        )
        self.status_label.grid(row=0, column=0, sticky="w")

        self.compute_label = ttk.Label(info_frame, text="Шагов Controller: 0", font=("Consolas", 10))
        self.compute_label.grid(row=0, column=1, sticky="e")

        self.result_label = ttk.Label(info_frame, text="Разность A \\ B: []", font=("Consolas", 10))
        self.result_label.grid(row=1, column=0, columnspan=2, pady=(4, 0), sticky="w")

        arrays_frame = ttk.LabelFrame(self, text="Указатели i и j", padding=8)
        arrays_frame.grid(row=2, column=0, pady=6, sticky="ew")
        ttk.Label(arrays_frame, text="A:", font=("Consolas", 10, "bold")).grid(row=0, column=0, padx=(0, 6))
        self.a_cells = ttk.Frame(arrays_frame)
        self.a_cells.grid(row=0, column=1, sticky="w")

        ttk.Label(arrays_frame, text="B:", font=("Consolas", 10, "bold")).grid(row=1, column=0, padx=(0, 6), pady=(6, 0))
        self.b_cells = ttk.Frame(arrays_frame)
        self.b_cells.grid(row=1, column=1, sticky="w", pady=(6, 0))

        log_frame = ttk.LabelFrame(self, text="Лог шагов", padding=8)
        log_frame.grid(row=3, column=0, pady=(6, 0), sticky="nsew")
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)

        self.log_list = tk.Listbox(log_frame, height=8, font=("Consolas", 10))
        self.log_list.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_list.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.log_list.configure(yscrollcommand=scroll.set)

    def set_step_callback(self, cb: Callable[[], None] | None) -> None:
        self._on_step_cb = cb

    def start_auto(self, delay_ms: int = 160) -> None:
        if not self._is_running or self._auto_running:
            return
        self._auto_running = True
        self._sync_controls()
        self._schedule_auto(delay_ms)

    def stop_auto(self) -> None:
        self._auto_running = False
        if self._after_id is not None:
            try:
                self.after_cancel(self._after_id)
            except tk.TclError:
                pass
            self._after_id = None
        self._sync_controls()

    def _schedule_auto(self, delay_ms: int) -> None:
        if not self._auto_running:
            return
        self._after_id = self.after(delay_ms, lambda: self._tick_auto(delay_ms))

    def _tick_auto(self, delay_ms: int) -> None:
        self._after_id = None
        if not self._auto_running or not self._is_running:
            self.stop_auto()
            return
        try:
            if self._on_step_cb is not None:
                self._on_step_cb()
            else:
                self.step_btn.invoke()
        except Exception as exc:
            self.stop_auto()
            self._is_running = False
            self._sync_controls()
            messagebox.showerror("Ошибка автопрогона", str(exc), parent=self)
            return
        if self._auto_running and self._is_running:
            self._schedule_auto(delay_ms)

    def reset_to_input(self) -> None:
        self.stop_auto()
        self._is_running = False
        self._step_num = 0
        self._compute_steps = 0
        self._result = []
        self.log_list.delete(0, tk.END)
        for widget in self.a_cells.winfo_children():
            widget.destroy()
        for widget in self.b_cells.winfo_children():
            widget.destroy()
        self.compute_label.configure(text="Шагов Controller: 0")
        self.result_label.configure(text="Разность A \\ B: []")
        self.status_label.configure(text="Режим ввода. Измените A и B и нажмите «Старт».")
        self._sync_controls()

    def _sync_controls(self) -> None:
        if self._is_running:
            self.a_entry.configure(state="disabled")
            self.b_entry.configure(state="disabled")
            self.start_btn.configure(state="disabled")
            busy_or_auto = self._auto_running
            self.step_btn.configure(state="disabled" if busy_or_auto else "normal")
            self.run_to_end_btn.configure(state="disabled" if busy_or_auto else "normal")
        else:
            self.a_entry.configure(state="normal")
            self.b_entry.configure(state="normal")
            self.start_btn.configure(state="normal")
            self.step_btn.configure(state="disabled")
            self.run_to_end_btn.configure(state="disabled")

    def read_start_input(self) -> StartPayload:
        a_vals = _parse_strictly_increasing(self.a_var.get(), "A")
        b_vals = _parse_strictly_increasing(self.b_var.get(), "B")

        self.stop_auto()
        self._step_num = 0
        self._compute_steps = 0
        self._result = []
        self._is_running = True
        self.log_list.delete(0, tk.END)
        self.compute_label.configure(text="Шагов Controller: 0")
        self.result_label.configure(text="Разность A \\ B: []")
        self.status_label.configure(text="Готово. Нажмите «Шаг» или «До конца».")
        self._sync_controls()
        self._render_array(self.a_cells, a_vals, prefix="A", ptr=0, highlight=None)
        self._render_array(self.b_cells, b_vals, prefix="B", ptr=0, highlight=None)
        return StartPayload(a=a_vals, b=b_vals)

    def show_step_cmd(self, cmd: ShowStepCommand) -> None:
        self._step_num += 1
        self._compute_steps = cmd.compute_steps
        if cmd.action == "emit":
            msg = f"A[{cmd.i}] < B[{cmd.j}]: {cmd.value} идёт в разность, i++"
            a_hi, b_hi = cmd.i - 1, None
        elif cmd.action == "tail_emit":
            msg = f"B закончился: {cmd.value} идёт в разность, i++"
            a_hi, b_hi = cmd.i - 1, None
        elif cmd.action == "skip_equal":
            msg = f"A[{cmd.i}] == B[{cmd.j}] ({cmd.value}): пропуск обоих"
            a_hi, b_hi = cmd.i - 1, cmd.j - 1
        else:
            msg = f"A[{cmd.i}] > B[{cmd.j}]: догоняем по B ({cmd.value}), j++"
            a_hi, b_hi = None, cmd.j - 1

        self.log_list.insert(tk.END, f"Шаг {self._step_num}: {msg}")
        self.log_list.see(tk.END)
        self.compute_label.configure(text=f"Шагов Controller: {self._compute_steps}")
        self.status_label.configure(text=msg)
        self._render_array(self.a_cells, cmd.a, prefix="A", ptr=cmd.i, highlight=a_hi)
        self._render_array(self.b_cells, cmd.b, prefix="B", ptr=cmd.j, highlight=b_hi)

    def apply(self, cmd: ApplyCommand) -> None:
        self._result.append(cmd.value)
        self.result_label.configure(text=f"Разность A \\ B: {self._result}")

    def show_status(self, cmd: StatusCommand) -> None:
        self._compute_steps = cmd.compute_steps
        self.compute_label.configure(text=f"Шагов Controller: {self._compute_steps}")
        self.status_label.configure(text=cmd.text)
        if cmd.finished:
            self._is_running = False
            self.stop_auto()

    def show_error(self, error: UIErrorInfo) -> None:
        self._is_running = False
        self.stop_auto()
        messagebox.showerror(error.title, error.message, parent=self)

    @staticmethod
    def _render_array(
        container: ttk.Frame,
        values: tuple[int, ...],
        *,
        prefix: str,
        ptr: int,
        highlight: int | None,
    ) -> None:
        for widget in container.winfo_children():
            widget.destroy()

        if not values:
            ttk.Label(container, text="пусто").grid(row=0, column=0)
            return

        for idx, val in enumerate(values):
            if idx == highlight and prefix == "A":
                bg, fg = "#4CAF50", "#FFFFFF"
            elif idx == highlight and prefix == "B":
                bg, fg = "#E53935", "#FFFFFF"
            elif idx == ptr:
                bg, fg = "#1976D2", "#FFFFFF"
            else:
                bg, fg = "#ECEFF1", "#37474F"

            cell = tk.Label(
                container,
                text=str(val),
                width=4,
                height=1,
                font=("Consolas", 11, "bold"),
                bg=bg,
                fg=fg,
                relief="solid",
                bd=1,
            )
            cell.grid(row=0, column=idx, padx=2, pady=1)
            lbl = tk.Label(container, text=f"{prefix}[{idx + 1}]", font=("Consolas", 8), fg="#607D8B")
            lbl.grid(row=1, column=idx)

__all__ = ["SetDifferenceWindow"]