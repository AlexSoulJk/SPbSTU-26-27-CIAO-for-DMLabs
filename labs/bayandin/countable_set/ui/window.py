"""Tkinter-окно визуализации перечисления конечных подмножеств N."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from ciao.visualization.tkinter_connection import BaseWindow, UIErrorInfo

from ..contracts import ControlsPresentation, DataPresentation, StatusPresentation


def _fmt_set(subset: tuple[int, ...] | None) -> str:
    """Форматирует одно подмножество в строку вида {1, 2} или ∅."""
    if subset is None:
        return "—"
    return "∅" if not subset else "{" + ", ".join(map(str, subset)) + "}"


def format_subsets(subsets: tuple[tuple[int, ...], ...], per_line: int = 5) -> str:
    """Форматирует последовательность подмножеств с переносом строки каждые per_line элементов."""
    if not subsets:
        return "—"
    formatted = [_fmt_set(s) for s in subsets]
    lines = [
        ", ".join(formatted[i : i + per_line])
        for i in range(0, len(formatted), per_line)
    ]
    return "\n".join(lines)


class SubsetsWindow(ttk.Frame, BaseWindow):
    """Окно визуализации без прямого доступа к Runtime."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        self.rowconfigure(3, weight=1)

        controls = ttk.Frame(self)
        controls.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        self.start_button = ttk.Button(controls, text="Старт")
        self.next_button = ttk.Button(controls, text="Следующий шаг", state="disabled")
        self.reset_button = ttk.Button(controls, text="Сброс", state="disabled")
        self.finish_button = ttk.Button(controls, text="Завершить")

        self.start_button.pack(side="left", padx=(0, 6))
        self.next_button.pack(side="left", padx=(0, 6))
        self.reset_button.pack(side="left", padx=(0, 6))
        self.finish_button.pack(side="left")

        metrics = ttk.LabelFrame(self, text="Текущее состояние", padding=8)
        metrics.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        self.step_var = tk.StringVar(value="Шаг: 0")
        self.n_var = tk.StringVar(value="n: 0")
        self.extracted_var = tk.StringVar(value="Извлечено S: —")
        self.current_var = tk.StringVar(value="Сгенерировано: —")

        ttk.Label(metrics, textvariable=self.step_var).grid(row=0, column=0, padx=8, sticky="w")
        ttk.Label(metrics, textvariable=self.n_var).grid(row=0, column=1, padx=8, sticky="w")
        ttk.Label(metrics, textvariable=self.extracted_var).grid(row=0, column=2, padx=8, sticky="w")
        ttk.Label(metrics, textvariable=self.current_var).grid(row=0, column=3, padx=8, sticky="w")

        queue_frame = ttk.LabelFrame(self, text="Очередь Q (слева — голова очереди)", padding=8)
        queue_frame.grid(row=2, column=0, sticky="nsew", pady=(0, 10))
        queue_frame.columnconfigure(0, weight=1)
        queue_frame.rowconfigure(0, weight=1)
        self.queue_text = tk.Text(queue_frame, height=5, width=64, wrap="word", state="disabled")
        self.queue_text.grid(row=0, column=0, sticky="nsew")

        history_frame = ttk.LabelFrame(self, text="Сгенерированные подмножества", padding=8)
        history_frame.grid(row=3, column=0, sticky="nsew", pady=(0, 10))
        history_frame.columnconfigure(0, weight=1)
        history_frame.rowconfigure(0, weight=1)
        self.history_text = tk.Text(history_frame, height=6, width=64, wrap="word", state="disabled")
        self.history_text.grid(row=0, column=0, sticky="nsew")

        self.status_var = tk.StringVar(value="Нажмите «Старт» для запуска генератора.")
        ttk.Label(self, textvariable=self.status_var).grid(row=4, column=0, sticky="w")

    @staticmethod
    def _set_text(widget: tk.Text, content: str) -> None:
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", content)
        widget.configure(state="disabled")

    def render_data(self, presentation: DataPresentation) -> None:
        self.step_var.set(f"Шаг: {presentation.step_count}")
        self.n_var.set(f"n: {presentation.n}")
        self.extracted_var.set(f"Извлечено S: {_fmt_set(presentation.extracted)}")
        self.current_var.set(f"Сгенерировано: {_fmt_set(presentation.current_subset)}")

        self._set_text(self.queue_text, format_subsets(presentation.queue))
        self._set_text(self.history_text, format_subsets(presentation.history))

    def render_controls(self, presentation: ControlsPresentation) -> None:
        self.start_button.configure(state="normal" if presentation.start_enabled else "disabled")
        self.next_button.configure(state="normal" if presentation.next_enabled else "disabled")
        self.reset_button.configure(state="normal" if presentation.reset_enabled else "disabled")
        self.finish_button.configure(state="normal" if presentation.finish_enabled else "disabled")

    def render_status(self, presentation: StatusPresentation) -> None:
        self.status_var.set(presentation.text)

    def show_error(self, error: UIErrorInfo) -> None:
        """Показывает сообщение об ошибке в статусе и всплывающем окне."""
        msg = getattr(error, "message", str(error))
        self.status_var.set(f"Ошибка: {msg}")
        messagebox.showerror("Ошибка", msg)


__all__ = ["SubsetsWindow"]