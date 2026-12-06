
"""Tkinter-интерфейс визуализатора алгоритма Евклида."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from ..contracts import (
    CalculationMode,
    ControlsPresentation,
    DataPresentation,
    StartInput,
    StatusPresentation,
)


class EuclideanWindow(ttk.Frame):
    """Окно управления и визуализации алгоритма Евклида."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=16)

        self.master = master

        self.a_var = tk.StringVar(value="252")
        self.b_var = tk.StringVar(value="105")

        self.mode_var = tk.StringVar(
            value=CalculationMode.STEP_BY_STEP.value
        )

        self.data_var = tk.StringVar(
            value="a = 252        b = 105        r = —"
        )
        self.result_var = tk.StringVar(value="НОД: —")
        self.iterations_var = tk.StringVar(value="Итерации: 0")
        self.ticks_var = tk.StringVar(value="Такты: 0")
        self.status_var = tk.StringVar(
            value="Введите два числа и выберите режим"
        )

        self._build_interface()

    def _build_interface(self) -> None:
        """Создаёт элементы интерфейса."""

        self.columnconfigure(0, weight=1)

        title = ttk.Label(
            self,
            text="Алгоритм Евклида",
            font=("Segoe UI", 18, "bold"),
        )
        title.grid(row=0, column=0, sticky="w", pady=(0, 16))

        input_frame = ttk.LabelFrame(
            self,
            text="Исходные данные",
            padding=10,
        )
        input_frame.grid(row=1, column=0, sticky="ew", pady=5)

        ttk.Label(input_frame, text="Число a:").grid(
            row=0, column=0, padx=5, pady=5
        )
        self.a_entry = ttk.Entry(
            input_frame,
            textvariable=self.a_var,
            width=14,
        )
        self.a_entry.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(input_frame, text="Число b:").grid(
            row=0, column=2, padx=5, pady=5
        )
        self.b_entry = ttk.Entry(
            input_frame,
            textvariable=self.b_var,
            width=14,
        )
        self.b_entry.grid(row=0, column=3, padx=5, pady=5)

        mode_frame = ttk.LabelFrame(
            self,
            text="Режим вычисления",
            padding=10,
        )
        mode_frame.grid(row=2, column=0, sticky="ew", pady=5)

        self.step_radio = ttk.Radiobutton(
            mode_frame,
            text="Пошаговый",
            variable=self.mode_var,
            value=CalculationMode.STEP_BY_STEP.value,
        )
        self.step_radio.grid(row=0, column=0, padx=8)

        self.automatic_radio = ttk.Radiobutton(
            mode_frame,
            text="До завершения",
            variable=self.mode_var,
            value=CalculationMode.RUN_TO_COMPLETION.value,
        )
        self.automatic_radio.grid(row=0, column=1, padx=8)

        self.data_label = ttk.Label(
            self,
            textvariable=self.data_var,
            font=("Consolas", 16, "bold"),
            anchor="center",
        )
        self.data_label.grid(
            row=3, column=0, sticky="ew", pady=(20, 10)
        )

        self.result_label = ttk.Label(
            self,
            textvariable=self.result_var,
            font=("Segoe UI", 15, "bold"),
            anchor="center",
        )
        self.result_label.grid(row=4, column=0, sticky="ew", pady=5)

        stats_frame = ttk.Frame(self)
        stats_frame.grid(row=5, column=0, pady=8)

        ttk.Label(
            stats_frame,
            textvariable=self.iterations_var,
        ).grid(row=0, column=0, padx=12)

        ttk.Label(
            stats_frame,
            textvariable=self.ticks_var,
        ).grid(row=0, column=1, padx=12)

        buttons = ttk.Frame(self)
        buttons.grid(row=6, column=0, pady=12)

        # Команды кнопкам назначает TkConnection.
        self.init_button = ttk.Button(
            buttons,
            text="Начать",
        )
        self.init_button.grid(row=0, column=0, padx=4)

        self.next_button = ttk.Button(
            buttons,
            text="Следующий шаг",
        )
        self.next_button.grid(row=0, column=1, padx=4)

        self.reset_button = ttk.Button(
            buttons,
            text="Сбросить",
        )
        self.reset_button.grid(row=0, column=2, padx=4)

        self.finish_button = ttk.Button(
            buttons,
            text="Завершить",
        )
        self.finish_button.grid(row=0, column=3, padx=4)

        self.status_label = ttk.Label(
            self,
            textvariable=self.status_var,
            anchor="center",
            wraplength=560,
        )
        self.status_label.grid(
            row=7, column=0, sticky="ew", pady=(12, 0)
        )

        self.render_controls(
            ControlsPresentation(
                True, True, False, False, False, False
            )
        )

    def read_start_input(self) -> StartInput:
        """Считывает и проверяет исходные данные."""

        try:
            a = int(self.a_var.get())
            b = int(self.b_var.get())
        except ValueError:
            messagebox.showerror(
                "Ошибка ввода",
                "Введите целые числа a и b.",
                parent=self,
            )
            raise ValueError("a и b должны быть целыми числами")

        if a < 0 or b < 0:
            messagebox.showerror(
                "Ошибка ввода",
                "Числа должны быть неотрицательными.",
                parent=self,
            )
            raise ValueError("Числа должны быть неотрицательными")

        if a == 0 and b == 0:
            messagebox.showerror(
                "Ошибка ввода",
                "Числа a и b не могут одновременно быть равны нулю.",
                parent=self,
            )
            raise ValueError("Оба числа не могут быть нулевыми")

        mode = CalculationMode(self.mode_var.get())

        return StartInput(
            a=a,
            b=b,
            mode=mode,
        )

    @staticmethod
    def _set_visible(
        widget: ttk.Widget,
        visible: bool,
    ) -> None:
        """Показывает или скрывает элемент интерфейса."""

        if visible:
            widget.grid()
        else:
            widget.grid_remove()

    def render_data(self, data: DataPresentation) -> None:
        """Обновляет отображение текущего состояния."""

        remainder = "—" if data.r is None else str(data.r)

        self.data_var.set(
            f"a = {data.a}        b = {data.b}        r = {remainder}"
        )

        self.iterations_var.set(
            f"Итерации: {data.iterations}"
        )
        self.ticks_var.set(
            f"Такты: {data.tick_count}"
        )

        if data.b == 0:
            self.result_var.set(f"НОД: {data.a}")
        else:
            self.result_var.set("НОД: вычисляется")

    def render_controls(
        self,
        presentation: ControlsPresentation,
    ) -> None:
        """Обновляет доступность кнопок и полей."""

        self._set_visible(
            self.init_button,
            presentation.show_init,
        )
        self._set_visible(
            self.next_button,
            presentation.show_next,
        )
        self._set_visible(
            self.reset_button,
            presentation.show_reset,
        )
        self._set_visible(
            self.finish_button,
            presentation.show_finish,
        )

        input_state = (
            "normal" if presentation.show_init else "disabled"
        )
        mode_state = (
            "normal" if presentation.mode_enabled else "disabled"
        )
        next_state = (
            "normal" if presentation.next_enabled else "disabled"
        )

        self.a_entry.configure(state=input_state)
        self.b_entry.configure(state=input_state)

        self.step_radio.configure(state=mode_state)
        self.automatic_radio.configure(state=mode_state)

        self.next_button.configure(state=next_state)

    def render_status(self, status: StatusPresentation) -> None:
        """Обновляет строку состояния."""

        self.status_var.set(status.text)


__all__ = ["EuclideanWindow"]
