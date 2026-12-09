"""Общие элементы окон: только Tkinter, без доступа к Runtime и модели."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox
from ciao.visualization import BaseWindow, UIErrorInfo


class StepWindow(ttk.Frame, BaseWindow):
    """Общий визуальный каркас; подтип реализует ввод и представление кадра."""

    TITLE = "CIAO"
    INPUT_LABEL = "Входные данные"
    DEFAULT = ""
    HELP = ""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=18)
        self._timer: str | None = None
        self.columnconfigure(0, weight=1)
        self.rowconfigure(4, weight=1)
        ttk.Label(self, text=self.TITLE, font=("TkDefaultFont", 19, "bold")).grid(row=0, column=0, sticky="w")
        ttk.Label(self, text=self.HELP, wraplength=820).grid(row=1, column=0, sticky="w", pady=(6, 12))
        form = ttk.Frame(self)
        form.grid(row=2, column=0, sticky="ew")
        form.columnconfigure(1, weight=1)
        ttk.Label(form, text=self.INPUT_LABEL).grid(row=0, column=0, sticky="w")
        self.input_var = tk.StringVar(master=self, value=self.DEFAULT)
        self.input_entry = ttk.Entry(form, textvariable=self.input_var)
        self.input_entry.grid(row=0, column=1, sticky="ew", padx=8)
        self.start_button = ttk.Button(form, text="Начать / заново")
        self.start_button.grid(row=0, column=2)
        controls = ttk.Frame(self)
        controls.grid(row=3, column=0, sticky="ew", pady=12)
        self.next_button = ttk.Button(controls, text="Следующий шаг", state="disabled")
        self.next_button.pack(side="left")
        self.auto = tk.BooleanVar(master=self, value=False)
        ttk.Checkbutton(controls, text="Автоматически", variable=self.auto).pack(side="left", padx=16)
        ttk.Label(controls, text="Интервал (мс):").pack(side="left")
        self.delay = tk.IntVar(master=self, value=400)
        ttk.Combobox(controls, textvariable=self.delay, values=(80, 150, 250, 400, 700, 1200),
                     state="readonly", width=7).pack(side="left", padx=6)
        self.body = ttk.Frame(self)
        self.body.grid(row=4, column=0, sticky="nsew")
        self.body.columnconfigure(0, weight=1)
        self.body.rowconfigure(1, weight=1)
        self.status = ttk.Label(self, text="Введите данные и нажмите «Начать».", wraplength=820)
        self.status.grid(row=5, column=0, sticky="ew", pady=(10, 0))
        self._poll()
        self.bind("<Destroy>", self._on_destroy, add="+")

    def _poll(self) -> None:
        # Таймер имитирует нажатие той же кнопки CIAO, не выполняет алгоритм.
        if self.auto.get() and not self.next_button.instate(["disabled"]):
            self.next_button.invoke()
        self._timer = self.after(max(80, int(self.delay.get())), self._poll)

    def _on_destroy(self, event: tk.Event) -> None:
        if event.widget is self and self._timer is not None:
            self.after_cancel(self._timer)
            self._timer = None

    def apply_controls(self, can_start: bool, can_step: bool) -> None:
        self.start_button.state(["!disabled"] if can_start else ["disabled"])
        self.input_entry.state(["!disabled"] if can_start else ["disabled"])
        self.next_button.state(["!disabled"] if can_step else ["disabled"])

    def show_error(self, error: UIErrorInfo) -> None:
        self.auto.set(False)
        messagebox.showerror(error.title, error.message, parent=self)
