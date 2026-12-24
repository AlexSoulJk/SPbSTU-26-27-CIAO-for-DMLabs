from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import ShowResultCommand, StartPayload, StatusCommand

class TupleIndexWindow(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=14)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)

        self._prev_d: int = 0
        self._step_num: int = 0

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
        self.step_btn.grid(row=0, column=3)

        state_frame = ttk.LabelFrame(self, text="Текущее состояние", padding=8)
        state_frame.grid(row=1, column=0, pady=(12, 6), sticky="ew")
        self.d_label = ttk.Label(state_frame, text="d = —", font=("Consolas", 11, "bold"))
        self.d_label.grid(row=0, column=0, sticky="w")
        self.status_label = ttk.Label(
            state_frame,
            text="Введите кортеж из 0 и 1 и нажмите «Старт»",
        )
        self.status_label.grid(row=1, column=0, pady=(4, 0), sticky="w")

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

    def read_start_input(self) -> StartPayload:
        raw = self.entry_var.get().replace(",", " ").split()
        values: list[int] = []
        for token in raw:
            if token not in {"0", "1"}:
                raise ValueError("Кортеж должен состоять только из 0 и 1")
            values.append(int(token))

        self._prev_d = 0
        self._step_num = 0
        self.log_list.delete(0, tk.END)
        self._render_cells(tuple(values), active_index=None)
        self.d_label.configure(text="d = 0")
        self.status_label.configure(text="Инициализация: d := 0, i := 1. Нажимайте «Шаг».")
        self.step_btn.configure(state="normal")
        return StartPayload(values=tuple(values))

    def show_result(self, cmd: ShowResultCommand) -> None:
        self._step_num += 1
        active_idx = cmd.index - 1 if cmd.index > 0 else None
        self.log_list.insert(
            tk.END,
            f"i={cmd.index}: d = 2 * {self._prev_d} + {cmd.current_bit} = {cmd.d}",
        )
        self.log_list.see(tk.END)
        self._prev_d = cmd.d
        self.d_label.configure(text=f"d = {cmd.d}")
        self._render_cells(cmd.x, active_index=active_idx)

    def show_status(self, cmd: StatusCommand) -> None:
        self.status_label.configure(text=cmd.text)
        if cmd.finished:
            self.step_btn.configure(state="disabled")

    def show_error(self, error: UIErrorInfo) -> None:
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