
"""Tkinter-интерфейс визуализатора Bubble Sort."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from ciao.visualization.ui import UIErrorInfo

from ..contracts import (
    CalculationMode,
    ControlsPresentation,
    DataPresentation,
    StartInput,
    StatusPresentation,
)


class BubbleSortWindow(ttk.Frame):
    """Окно управления и визуализации сортировки пузырьком."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)

        self.columnconfigure(0, weight=1)

        self.values_var = tk.StringVar(value="8, 3, 6, 1, 5, 2")
        self.mode_var = tk.StringVar(
            value=CalculationMode.STEP_BY_STEP.value
        )
        self.status_var = tk.StringVar(
            value="Введите массив и нажмите «Начать»."
        )

        ttk.Label(
            self,
            text="Массив целых чисел:",
        ).grid(row=0, column=0, sticky="w")

        self.values_entry = ttk.Entry(
            self,
            textvariable=self.values_var,
            width=45,
        )
        self.values_entry.grid(
            row=1, column=0, sticky="ew", pady=(4, 10)
        )

        mode_frame = ttk.LabelFrame(
            self,
            text="Режим работы",
            padding=8,
        )
        mode_frame.grid(
            row=2, column=0, sticky="ew", pady=(0, 10)
        )

        self.step_radio = ttk.Radiobutton(
            mode_frame,
            text="Пошаговый",
            variable=self.mode_var,
            value=CalculationMode.STEP_BY_STEP.value,
        )
        self.step_radio.pack(side="left", padx=5)

        self.auto_radio = ttk.Radiobutton(
            mode_frame,
            text="Автоматический",
            variable=self.mode_var,
            value=CalculationMode.RUN_TO_COMPLETION.value,
        )
        self.auto_radio.pack(side="left", padx=5)

        buttons = ttk.Frame(self)
        buttons.grid(
            row=3, column=0, sticky="ew", pady=(0, 10)
        )

        self.init_button = ttk.Button(
            buttons, text="Начать"
        )
        self.init_button.pack(side="left", padx=(0, 5))

        self.next_button = ttk.Button(
            buttons, text="Следующий шаг"
        )
        self.next_button.pack(side="left", padx=5)

        self.reset_button = ttk.Button(
            buttons, text="Сбросить"
        )
        self.reset_button.pack(side="left", padx=5)

        self.finish_button = ttk.Button(
            buttons, text="Завершить"
        )
        self.finish_button.pack(side="left", padx=5)

        self.canvas = tk.Canvas(
            self,
            height=280,
            background="white",
            highlightthickness=1,
            highlightbackground="#cccccc",
        )
        self.canvas.grid(
            row=4, column=0, sticky="ew", pady=(0, 10)
        )

        self.status_label = ttk.Label(
            self,
            textvariable=self.status_var,
            wraplength=650,
        )
        self.status_label.grid(
            row=5, column=0, sticky="w"
        )

        self.stats_label = ttk.Label(self, text="")
        self.stats_label.grid(
            row=6, column=0, sticky="w", pady=(8, 0)
        )

        self.render_controls(
            ControlsPresentation(
                show_init=True,
                mode_enabled=True,
                show_next=False,
                next_enabled=False,
                show_reset=False,
                show_finish=False,
            )
        )

    def show_error(self, error: UIErrorInfo) -> None:
        """Отображает структурированную ошибку интерфейса."""

        messagebox.showerror(
            title=error.title,
            message=error.message,
            parent=self,
        )

    def read_start_input(self) -> StartInput:
        """Считывает и проверяет исходный массив и выбранный режим."""

        raw_values = (
            self.values_var.get()
            .replace(";", " ")
            .replace(",", " ")
        )

        try:
            values = tuple(
                int(value) for value in raw_values.split()
            )
        except ValueError as error:
            raise ValueError(
                "Введите целые числа через пробел или запятую."
            ) from error

        if not values:
            raise ValueError("Массив не должен быть пустым.")

        mode = CalculationMode(self.mode_var.get())

        return StartInput(
            values=values,
            mode=mode,
        )

    def render_data(self, data: DataPresentation) -> None:
        """Отображает массив и выделяет текущую пару элементов."""

        self.canvas.delete("all")

        values = data.values
        width = max(self.canvas.winfo_width(), 500)
        height = 280

        if not values:
            self.stats_label.configure(text="Массив пуст.")
            return

        minimum = min(0, min(values))
        maximum = max(0, max(values))
        value_range = max(maximum - minimum, 1)

        margin_x = 30
        margin_y = 25
        baseline = height - 45
        available_height = baseline - margin_y

        bar_width = max(
            4,
            (width - 2 * margin_x) / len(values) * 0.65,
        )
        slot_width = (width - 2 * margin_x) / len(values)

        zero_y = baseline - (
            (0 - minimum) / value_range
        ) * available_height

        self.canvas.create_line(
            margin_x,
            zero_y,
            width - margin_x,
            zero_y,
            fill="#777777",
        )

        for index, value in enumerate(values):
            center_x = margin_x + slot_width * (index + 0.5)

            value_y = baseline - (
                (value - minimum) / value_range
            ) * available_height

            x1 = center_x - bar_width / 2
            x2 = center_x + bar_width / 2
            y1 = min(zero_y, value_y)
            y2 = max(zero_y, value_y)

            selected = (
                data.selected_pair is not None
                and index in data.selected_pair
            )

            color = "#e67e22" if selected else "#4b8bbe"

            self.canvas.create_rectangle(
                x1,
                y1,
                x2,
                y2,
                fill=color,
                outline="",
            )

            self.canvas.create_text(
                center_x,
                y1 - 10,
                text=str(value),
                font=("Arial", 9),
            )

            self.canvas.create_text(
                center_x,
                height - 20,
                text=str(index),
                fill="#555555",
            )

        self.stats_label.configure(
            text=(
                f"Сравнения: {data.comparisons}    "
                f"Обмены: {data.swaps}    "
                f"Шаги: {data.tick_count}"
            )
        )

    def render_controls(
        self,
        controls: ControlsPresentation,
    ) -> None:
        """Обновляет доступность кнопок и элементов управления."""

        self._set_visible(
            self.init_button, controls.show_init
        )
        self._set_visible(
            self.next_button, controls.show_next
        )
        self._set_visible(
            self.reset_button, controls.show_reset
        )
        self._set_visible(
            self.finish_button, controls.show_finish
        )

        self.next_button.configure(
            state=(
                "normal"
                if controls.next_enabled
                else "disabled"
            )
        )

        mode_state = (
            "normal"
            if controls.mode_enabled
            else "disabled"
        )

        self.values_entry.configure(state=mode_state)
        self.step_radio.configure(state=mode_state)
        self.auto_radio.configure(state=mode_state)

    @staticmethod
    def _set_visible(
        widget: ttk.Widget,
        visible: bool,
    ) -> None:
        if visible:
            widget.pack_configure()
        else:
            widget.pack_forget()

    def render_status(self, status: StatusPresentation) -> None:
        """Обновляет текст состояния программы."""

        self.status_var.set(status.text)
