"""Окно Bubble Sort: массив показан как ряд ячеек."""

from __future__ import annotations
import tkinter as tk
from tkinter import messagebox, ttk
from ciao.visualization import BaseWindow, UIErrorInfo
from ..contracts import (
    BoardPresentation,
    ControlPresentation,
    RunMode,
    StartRequest,
    StatusPresentation,
)


_MODE_LABELS = {
    "По шагам": RunMode.STEP_BY_STEP,
    "Автоматически": RunMode.AUTOMATIC,
}

def parse_values(source: str) -> tuple[int, ...]:
    """Разбирает список целых чисел."""

    tokens = source.replace(",", " ").replace(";", " ").split()
    values: list[int] = []
    for token in tokens:
        try:
            values.append(int(token))
        except ValueError as error:
            raise ValueError(f"\"{token}\" не является целым числом.") from error

    if len(values) > 20:
        raise ValueError("В визуализацию нормально влезает не более 20 элементов.")
    return tuple(values)


class BubbleSortWindow(ttk.Frame, BaseWindow):
    """Window содержит только Tkinter-виджеты и не обращается к Runtime."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=16)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        self._values_var = tk.StringVar(self, value="5, 3, 5, 2, 1, 2")
        self._mode_var = tk.StringVar(self, value="По шагам")
        self._title_var = tk.StringVar(self, value="Ожидание запуска")
        self._message_var = tk.StringVar(
            self, value="Введите числа и выберите режим сортировки."
        )
        self._stats_var = tk.StringVar(self, value="Сравнений: 0    Обменов: 0")

        self._build_header()
        self._build_input_panel()
        self._build_board_panel()
        self._build_explanation_panel()
        self._build_buttons()

        self.render_board(
            BoardPresentation(
                values=parse_values(self._values_var.get()),
                active_pair=None,
                sorted_suffix=0,
                pass_number=1,
                comparisons=0,
                swaps=0,
                left_before=None,
                right_before=None,
                swapped=None,
                completed=False,
            )
        )
        self.render_controls(ControlPresentation(True, False, False, False, True, True))

    def _build_header(self) -> None:
        header = ttk.Frame(self)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ttk.Label(
            header,
            text="Сортировка пузырьком",
            font=("Segoe UI", 18, "bold"),
        ).pack(anchor="w")

    def _build_input_panel(self) -> None:
        panel = ttk.LabelFrame(self, text="Параметры запуска", padding=10)
        panel.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        panel.columnconfigure(1, weight=1)

        ttk.Label(panel, text="Массив:").grid(row=0, column=0, sticky="w")
        self._values_entry = ttk.Entry(panel, textvariable=self._values_var)
        self._values_entry.grid(row=0, column=1, sticky="ew", padx=(10, 18))

        ttk.Label(panel, text="Режим:").grid(row=0, column=2, sticky="e")
        self._mode_box = ttk.Combobox(
            panel,
            textvariable=self._mode_var,
            values=tuple(_MODE_LABELS.keys()),
            state="readonly",
            width=18,
        )
        self._mode_box.grid(row=0, column=3, sticky="e", padx=(10, 0))

    def _build_board_panel(self) -> None:
        panel = ttk.LabelFrame(self, text="Массив", padding=10)
        panel.grid(row=2, column=0, sticky="nsew", pady=(0, 12))
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(0, weight=1)

        self._canvas = tk.Canvas(
            panel,
            height=190,
            background="#f4f6fa",
            highlightthickness=1,
            highlightbackground="#d8dee9",
        )
        self._canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(panel, orient="horizontal", command=self._canvas.xview)
        scrollbar.grid(row=1, column=0, sticky="ew", pady=(5, 0))
        self._canvas.configure(xscrollcommand=scrollbar.set)

        legend = ttk.Frame(panel)
        legend.grid(row=2, column=0, sticky="w", pady=(9, 0))
        for swatch, label in (
            ("#f6c177", "пара"),
            ("#a7c7e7", "остальные"),
            ("#a8d5ba", "готово"),
        ):
            chip = tk.Label(legend, width=2, background=swatch, relief="solid", bd=1)
            chip.pack(side="left", padx=(0, 4))
            ttk.Label(legend, text=label).pack(side="left", padx=(0, 16))

    def _build_explanation_panel(self) -> None:
        panel = ttk.LabelFrame(self, text="Шаг", padding=10)
        panel.grid(row=3, column=0, sticky="ew", pady=(0, 12))
        panel.columnconfigure(0, weight=1)
        ttk.Label(panel, textvariable=self._title_var, font=("Segoe UI", 11, "bold")).grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(panel, textvariable=self._message_var, wraplength=780).grid(
            row=1, column=0, sticky="w", pady=(4, 8)
        )
        ttk.Label(panel, textvariable=self._stats_var, font=("Consolas", 10)).grid(
            row=2, column=0, sticky="w"
        )

    def _build_buttons(self) -> None:
        buttons = ttk.Frame(self)
        buttons.grid(row=4, column=0, sticky="ew")
        self.start_button = ttk.Button(buttons, text="Начать сортировку")
        self.next_button = ttk.Button(buttons, text="Следующее сравнение")
        self.reset_button = ttk.Button(buttons, text="Сбросить")
        self.start_button.pack(side="left", padx=(0, 8))
        self.next_button.pack(side="left", padx=8)
        self.reset_button.pack(side="left", padx=8)

    def read_start_input(self) -> StartRequest:
        """Возвращает DTO либо поднимает ValueError для TkConnection.show_error."""

        values = parse_values(self._values_var.get())
        mode = _MODE_LABELS[self._mode_var.get()]
        return StartRequest(values=values, mode=mode)

    def render_board(self, presentation: BoardPresentation) -> None:
        """Перерисовывает ленту ячеек и выделяет последнюю сравниваемую пару."""

        canvas = self._canvas
        canvas.delete("all")
        values = presentation.values
        if not values:
            canvas.create_text(
                380,
                82,
                text="Пустой массив",
                fill="#596579",
                font=("Segoe UI", 13, "italic"),
            )
            canvas.configure(scrollregion=(0, 0, 760, 190))
            self._stats_var.set("Сравнений: 0    Обменов: 0")
            return

        cell_width = 66
        cell_height = 62
        gap = 14
        start_x = 28
        top_y = 40
        n = len(values)

        for index, value in enumerate(values):
            x0 = start_x + index * (cell_width + gap)
            x1 = x0 + cell_width
            y0 = top_y
            y1 = y0 + cell_height
            is_sorted = presentation.completed or index >= n - presentation.sorted_suffix
            is_active = presentation.active_pair is not None and index in presentation.active_pair

            if is_sorted:
                fill, outline = "#a8d5ba", "#39845a"
            elif is_active:
                fill, outline = "#f6c177", "#b36b16"
            else:
                fill, outline = "#a7c7e7", "#477da8"

            canvas.create_rectangle(
                x0, y0, x1, y1, fill=fill, outline=outline, width=2
            )
            canvas.create_text(
                (x0 + x1) / 2,
                y0 + cell_height / 2,
                text=str(value),
                fill="#172033",
                font=("Segoe UI", 13, "bold"),
            )
            canvas.create_text(
                (x0 + x1) / 2,
                y1 + 18,
                text=str(index),
                fill="#596579",
                font=("Segoe UI", 8),
            )

        if presentation.active_pair is not None and not presentation.completed:
            left_index, right_index = presentation.active_pair
            left_center = start_x + left_index * (cell_width + gap) + cell_width / 2
            right_center = start_x + right_index * (cell_width + gap) + cell_width / 2
            marker_y = top_y + cell_height + 42
            canvas.create_text(
                (left_center + right_center) / 2,
                marker_y,
                text="обмен" if presentation.swapped else "сравнение",
                fill="#596579",
                font=("Segoe UI", 9),
            )

        required_width = start_x * 2 + n * cell_width + max(0, n - 1) * gap
        canvas.configure(scrollregion=(0, 0, max(760, required_width), 190))
        self._stats_var.set(
            f"Проход: {max(1, presentation.pass_number)}    "
            f"Сравнений: {presentation.comparisons}    "
            f"Обменов: {presentation.swaps}"
        )

    def render_controls(self, presentation: ControlPresentation) -> None:
        self.start_button.configure(
            state="normal" if presentation.start_enabled else "disabled"
        )
        self.next_button.configure(
            state="normal" if presentation.next_enabled else "disabled"
        )
        if presentation.next_visible:
            self.next_button.pack_configure()
        else:
            self.next_button.pack_forget()
        self.reset_button.configure(
            state="normal" if presentation.reset_enabled else "disabled"
        )
        self._values_entry.configure(
            state="normal" if presentation.inputs_enabled else "disabled"
        )
        self._mode_box.configure(
            state="readonly" if presentation.mode_enabled else "disabled"
        )

    def render_status(self, presentation: StatusPresentation) -> None:
        self._title_var.set(presentation.title)
        self._message_var.set(presentation.message)

    def show_error(self, error: UIErrorInfo) -> None:
        """Единая точка отображения ошибок, переданных TkConnection."""

        messagebox.showerror(error.title, error.message, parent=self)


__all__ = ["BubbleSortWindow", "parse_values"]
