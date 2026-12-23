from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import (
    ShowDigitCommand,
    ShowResultCommand,
    StartPayload,
    StatusCommand,
)

class BinaryVisualizerWindow(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=14)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)

        self._prev_n: int = 0
        self._step_num: int = 0

        input_frame = ttk.Frame(self)
        input_frame.grid(row=0, column=0, sticky="ew")
        input_frame.columnconfigure(1, weight=1)

        ttk.Label(input_frame, text="Число N(≥0):").grid(row=0, column=0, sticky="w")
        self.entry_var = tk.StringVar(master=self, value="66")
        self.entry = ttk.Entry(input_frame, textvariable=self.entry_var, font=("Consolas", 11))
        self.entry.grid(row=0, column=1, padx=8, sticky="ew")

        self.start_btn = ttk.Button(input_frame, text="Старт")
        self.start_btn.grid(row=0, column=2, padx=(0, 6))

        self.step_btn = ttk.Button(input_frame, text="Шаг", state="disabled")
        self.step_btn.grid(row=0, column=3)

        state_frame = ttk.LabelFrame(self, text="Текущее состояние алгоритма", padding=8)
        state_frame.grid(row=1, column=0, pady=(12, 6), sticky="ew")
        self.digit_label = ttk.Label(state_frame, text="Текущее N: —", font=("Consolas", 11, "bold"))
        self.digit_label.grid(row=0, column=0, sticky="w")
        self.status_label = ttk.Label(state_frame, text="Введите N ≥ 0 и нажмите «Старт»")
        self.status_label.grid(row=1, column=0, pady=(4, 0), sticky="w")

        bits_frame = ttk.LabelFrame(self, text="Биты (младшие → старшие)", padding=8)
        bits_frame.grid(row=2, column=0, pady=6, sticky="ew")
        self.bits_container = ttk.Frame(bits_frame)
        self.bits_container.grid(row=0, column=0, sticky="w")

        log_frame = ttk.LabelFrame(self, text="История шагов (деление на 2)", padding=8)
        log_frame.grid(row=3, column=0, pady=(6, 0), sticky="nsew")
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)

        self.log_list = tk.Listbox(log_frame, height=8, font=("Consolas", 10))
        self.log_list.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_list.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.log_list.configure(yscrollcommand=scroll.set)

    def read_start_input(self) -> StartPayload:
        raw = self.entry_var.get().strip()
        value = int(raw)
        if value < 0:
            raise ValueError("N должно быть ≥ 0")

        self._prev_n = value
        self._step_num = 0
        self.log_list.delete(0, tk.END)
        self._render_bit_cells(())
        self.digit_label.configure(text=f"Текущее N: {value}")
        self.status_label.configure(text="Нажимайте «Шаг».")
        self.step_btn.configure(state="normal")
        return StartPayload(n=value)

    def show_digit(self, cmd: ShowDigitCommand) -> None:
        self._step_num += 1
        remainder = self._prev_n % 2
        self.log_list.insert(
            tk.END,
            f"Шаг {self._step_num}: {self._prev_n} ÷ 2 = {cmd.n}  (остаток {remainder})",
        )
        self.log_list.see(tk.END)
        self._prev_n = cmd.n
        self.digit_label.configure(text=f"Текущее N: {cmd.n}")

    def show_result(self, cmd: ShowResultCommand) -> None:
        self._render_bit_cells(cmd.bits)

    def show_status(self, cmd: StatusCommand) -> None:
        self.status_label.configure(text=cmd.text)
        if cmd.finished:
            self.step_btn.configure(state="disabled")

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message, parent=self)

    def _render_bit_cells(self, bits: tuple[int, ...]) -> None:
        for widget in self.bits_container.winfo_children():
            widget.destroy()

        if not bits:
            ttk.Label(self.bits_container, text="—").grid(row=0, column=0)
            return

        for i, bit in enumerate(bits):
            bg = "#4CAF50" if bit == 1 else "#ECEFF1"
            fg = "#FFFFFF" if bit == 1 else "#37474F"
            cell = tk.Label(
                self.bits_container,
                text=str(bit),
                width=3,
                height=1,
                font=("Consolas", 12, "bold"),
                bg=bg,
                fg=fg,
                relief="solid",
                bd=1,
            )
            cell.grid(row=0, column=i, padx=3, pady=2)
            idx_lbl = tk.Label(
                self.bits_container,
                text=f"2^{i}",
                font=("Consolas", 8),
                fg="#607D8B",
            )
            idx_lbl.grid(row=1, column=i)

__all__ = ["BinaryVisualizerWindow"]