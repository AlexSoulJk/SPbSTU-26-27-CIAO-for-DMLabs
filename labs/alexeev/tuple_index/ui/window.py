from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import ShowResultCommand, StartPayload, StatusCommand

class TupleIndexWindow(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=14)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)

        self._prev_d: int = 0
        self._step_num: int = 0
        self._compute_steps: int = 0
        self._is_running: bool = False
        self._auto_running: bool = False
        self._after_id: str | None = None
        self._on_step_cb: Callable[[], None] | None = None

        input_frame = ttk.Frame(self)
        input_frame.grid(row=0, column=0, sticky="ew")
        input_frame.columnconfigure(1, weight=1)

        ttk.Label(input_frame, text="Кортеж x (0/1; разделение ,):").grid(row=0, column=0, sticky="w")
        self.entry_var = tk.StringVar(master=self, value="1, 0, 1, 0, 0, 1, 0")
        self.entry = ttk.Entry(input_frame, textvariable=self.entry_var, font=("Consolas", 11))
        self.entry.grid(row=0, column=1, padx=8, sticky="ew")

        self.start_btn = ttk.Button(input_frame, text="Старт")
        self.start_btn.grid(row=0, column=2, padx=(0, 6))

        self.step_btn = ttk.Button(input_frame, text="Шаг", state="disabled")
        self.step_btn.grid(row=0, column=3, padx=(0, 6))

        self.run_to_end_btn = ttk.Button(
            input_frame,
            text="До конца",
            state="disabled",
            command=self.start_auto,
        )
        self.run_to_end_btn.grid(row=0, column=4, padx=(0, 6))

        self.reset_btn = ttk.Button(input_frame, text="Сброс", command=self.reset_to_input)
        self.reset_btn.grid(row=0, column=5)

        state_frame = ttk.LabelFrame(self, text="Текущее состояние", padding=8)
        state_frame.grid(row=1, column=0, pady=(12, 6), sticky="ew")
        state_frame.columnconfigure(1, weight=1)

        self.d_label = ttk.Label(state_frame, text="d = —", font=("Consolas", 11, "bold"))
        self.d_label.grid(row=0, column=0, sticky="w")

        self.compute_label = ttk.Label(state_frame, text="Шагов Controller: 0", font=("Consolas", 10))
        self.compute_label.grid(row=0, column=1, sticky="e")

        self.status_label = ttk.Label(
            state_frame,
            text="Введите кортеж из 0 и 1 и нажмите «Старт»",
        )
        self.status_label.grid(row=1, column=0, columnspan=2, pady=(4, 0), sticky="w")

        tuple_frame = ttk.LabelFrame(self, text="Элементы кортежа x[1..n]", padding=8)
        tuple_frame.grid(row=2, column=0, pady=6, sticky="ew")
        self.cells_container = ttk.Frame(tuple_frame)
        self.cells_container.grid(row=0, column=0, sticky="w")

        log_frame = ttk.LabelFrame(self, text="История шагов: d := 2 * d + x[i]", padding=8)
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
        self._prev_d = 0
        self._step_num = 0
        self._compute_steps = 0
        self.log_list.delete(0, tk.END)
        for widget in self.cells_container.winfo_children():
            widget.destroy()
        self.d_label.configure(text="d = —")
        self.compute_label.configure(text="Шагов Controller: 0")
        self.status_label.configure(text="Режим ввода. Измените кортеж и нажмите «Старт».")
        self._sync_controls()

    def _sync_controls(self) -> None:
        if self._is_running:
            self.entry.configure(state="disabled")
            self.start_btn.configure(state="disabled")
            busy_or_auto = self._auto_running
            self.step_btn.configure(state="disabled" if busy_or_auto else "normal")
            self.run_to_end_btn.configure(state="disabled" if busy_or_auto else "normal")
        else:
            self.entry.configure(state="normal")
            self.start_btn.configure(state="normal")
            self.step_btn.configure(state="disabled")
            self.run_to_end_btn.configure(state="disabled")

    def read_start_input(self) -> StartPayload:
        raw = self.entry_var.get().replace(",", " ").split()
        if not raw:
            raise ValueError("Введите кортеж из нулей и единиц (например: 1, 0, 1, 0).")
        values: list[int] = []
        for token in raw:
            if token not in {"0", "1"}:
                raise ValueError(
                    f"Некорректный элемент «{token}»: кортеж должен состоять только из 0 и 1."
                )
            values.append(int(token))

        self.stop_auto()
        self._prev_d = 0
        self._step_num = 0
        self._compute_steps = 0
        self._is_running = True
        self.log_list.delete(0, tk.END)
        self._render_cells(tuple(values), active_index=None)
        self.d_label.configure(text="d = 0")
        self.compute_label.configure(text="Шагов Controller: 0")
        self.status_label.configure(
            text="Инициализация: d := 0, i := 1. Нажмите «Шаг» или «До конца»."
        )
        self._sync_controls()
        return StartPayload(values=tuple(values))

    def show_result(self, cmd: ShowResultCommand) -> None:
        self._step_num += 1
        self._compute_steps = cmd.compute_steps
        active_idx = cmd.index - 1 if cmd.index > 0 else None
        self.log_list.insert(
            tk.END,
            f"i={cmd.index}: d = 2 * {self._prev_d} + {cmd.current_bit} = {cmd.d}",
        )
        self.log_list.see(tk.END)
        self._prev_d = cmd.d
        self.d_label.configure(text=f"d = {cmd.d}")
        self.compute_label.configure(text=f"Шагов Controller: {self._compute_steps}")
        self._render_cells(cmd.x, active_index=active_idx)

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

    def _render_cells(self, values: tuple[int, ...], *, active_index: int | None) -> None:
        for widget in self.cells_container.winfo_children():
            widget.destroy()

        if not values:
            ttk.Label(self.cells_container, text="пусто (d = 0)").grid(row=0, column=0)
            return

        for idx, val in enumerate(values):
            is_active = idx == active_index
            is_done = active_index is not None and idx < active_index
            if is_active:
                bg, fg = "#1976D2", "#FFFFFF"
            elif is_done:
                bg, fg = "#4CAF50", "#FFFFFF"
            else:
                bg, fg = "#ECEFF1", "#37474F"

            cell = tk.Label(
                self.cells_container,
                text=str(val),
                width=3,
                height=1,
                font=("Consolas", 12, "bold"),
                bg=bg,
                fg=fg,
                relief="solid",
                bd=1,
            )
            cell.grid(row=0, column=idx, padx=3, pady=2)
            lbl = tk.Label(
                self.cells_container,
                text=f"x[{idx + 1}]",
                font=("Consolas", 8),
                fg="#607D8B",
            )
            lbl.grid(row=1, column=idx)

__all__ = ["TupleIndexWindow"]