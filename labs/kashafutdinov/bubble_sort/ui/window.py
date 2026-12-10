"""Tkinter Window визуализатора «Сортировка пузырьком» без доступа к Runtime."""

from __future__ import annotations

import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import (
    CalculationMode,
    ControlsPresentation,
    DataPresentation,
    StartInput,
    StatusPresentation,
    StepAction,
)

DEFAULT_VALUES = (5, 1, 4, 2, 8, 3)

PRESETS: dict[str, tuple[int, ...]] = {
    "Стандартный пример: 5, 1, 4, 2, 8, 3": (5, 1, 4, 2, 8, 3),
    "Обратный порядок (худший случай)": (7, 6, 5, 4, 3, 2, 1),
    "Уже отсортированный массив": (1, 2, 3, 4, 5),
    "Отрицательные числа и повторы": (4, -2, 0, -2, 7, 1),
}

_MODE_LABELS = {
    CalculationMode.STEP_BY_STEP: "Пошаговый",
    CalculationMode.RUN_TO_COMPLETION: "До конца",
}
_LABEL_TO_MODE = {label: mode for mode, label in _MODE_LABELS.items()}


def parse_int_array(raw: str) -> tuple[int, ...]:
    """Разбирает строку целых чисел."""

    tokens = raw.replace(",", " ").replace(";", " ").split()
    values: list[int] = []
    for token in tokens:
        try:
            values.append(int(token))
        except ValueError as exc:
            raise ValueError(f"Некорректное целое число: {token!r}") from exc
    return tuple(values)


@dataclass(frozen=True, slots=True)
class _InitialConfig:
    data: DataPresentation
    controls: ControlsPresentation
    status: StatusPresentation


_INITIAL_CONFIG = _InitialConfig(
    data=DataPresentation(
        values=DEFAULT_VALUES,
        i=0,
        j=0,
        compared_j=None,
        sorted_tail=0,
        comparisons=0,
        swaps=0,
        tick_count=0,
        step_count=0,
        act=StepAction.INIT,
        caption="Нажмите «Начать», чтобы запустить сортировку пузырьком",
    ),
    controls=ControlsPresentation(True, True, False, False, False, False),
    status=StatusPresentation("Введите массив целых чисел и выберите режим"),
)


class _BubbleCanvas(ttk.Frame):
    """Отображает массив (show_array) в виде столбцов, ячеек и маркеров сравнения."""

    BAR_W = 54
    BAR_GAP = 14
    LEFT_X = 48
    TOP_Y = 36
    BAR_AREA_H = 175
    CELL_Y = 228
    CELL_H = 38
    CANVAS_H = 352

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.columnconfigure(0, weight=1)
        self._canvas = tk.Canvas(
            self,
            width=720,
            height=self.CANVAS_H,
            background="#ffffff",
            highlightthickness=1,
            highlightbackground="#c8ced6",
        )
        self._xscroll = ttk.Scrollbar(
            self,
            orient="horizontal",
            command=self._canvas.xview,
        )
        self._canvas.configure(xscrollcommand=self._xscroll.set)
        self._canvas.grid(row=0, column=0, sticky="ew")
        self._xscroll.grid(row=1, column=0, sticky="ew")

        info = ttk.Frame(self, padding=(4, 8, 4, 2))
        info.grid(row=2, column=0, sticky="ew")
        info.columnconfigure(0, weight=1)
        self._caption_label = ttk.Label(
            info,
            font=("Segoe UI", 10, "bold"),
            wraplength=700,
            justify="left",
        )
        self._caption_label.grid(row=0, column=0, sticky="w")
        self._meta_label = ttk.Label(
            info,
            font=("Consolas", 9),
            foreground="#4b5563",
        )
        self._meta_label.grid(row=1, column=0, sticky="w", pady=(3, 0))

    def render(self, presentation: DataPresentation) -> None:
        c = self._canvas
        c.delete("all")

        values = presentation.values
        n = len(values)

        if n == 0:
            c.create_text(
                360,
                160,
                text="Массив пуст (n = 0)",
                font=("Segoe UI", 13, "italic"),
                fill="#6b7280",
            )
            self._update_caption(presentation)
            c.configure(scrollregion=(0, 0, 720, self.CANVAS_H))
            return

        min_v = min(values)
        max_v = max(values)
        span = max_v - min_v
        baseline_y = self.TOP_Y + self.BAR_AREA_H
        sorted_start = n - presentation.sorted_tail

        for idx, val in enumerate(values):
            x1 = self.LEFT_X + idx * (self.BAR_W + self.BAR_GAP)
            x2 = x1 + self.BAR_W

            if presentation.act is StepAction.DONE or idx >= sorted_start:
                fill = "#b8f2b8"
                outline = "#15803d"
            elif (
                presentation.compared_j is not None
                and idx in (presentation.compared_j, presentation.compared_j + 1)
            ):
                if presentation.act is StepAction.SWAP:
                    fill = "#ffd19a"
                    outline = "#c2410c"
                else:
                    fill = "#bfdbfe"
                    outline = "#1d4ed8"
            else:
                fill = "#e5e7eb"
                outline = "#4b5563"

            if span == 0:
                bar_h = self.BAR_AREA_H * 0.55
            else:
                norm = (val - min_v) / span
                bar_h = 26 + norm * (self.BAR_AREA_H - 36)
            y1 = baseline_y - bar_h

            # Столбец
            c.create_rectangle(
                x1, y1, x2, baseline_y, fill=fill, outline=outline, width=1.6
            )
            c.create_text(
                (x1 + x2) / 2,
                y1 - 16,
                text=str(val),
                font=("Segoe UI", 10, "bold"),
                fill="#111827",
            )

            # Ячейка массива с индексом
            c.create_rectangle(
                x1,
                self.CELL_Y,
                x2,
                self.CELL_Y + self.CELL_H,
                fill=fill,
                outline=outline,
                width=1.4,
            )
            c.create_text(
                (x1 + x2) / 2,
                self.CELL_Y + self.CELL_H / 2,
                text=str(val),
                font=("Segoe UI", 11, "bold"),
                fill="#111827",
            )
            c.create_text(
                (x1 + x2) / 2,
                self.CELL_Y + self.CELL_H + 16,
                text=f"[{idx}]",
                font=("Consolas", 9),
                fill="#6b7280",
            )

        # Маркер сравниваемой пары (j, j + 1)
        if presentation.compared_j is not None:
            idx = presentation.compared_j
            cx1 = self.LEFT_X + idx * (self.BAR_W + self.BAR_GAP) + self.BAR_W / 2
            cx2 = (
                self.LEFT_X + (idx + 1) * (self.BAR_W + self.BAR_GAP) + self.BAR_W / 2
            )
            y_bracket = self.CELL_Y + self.CELL_H + 34
            color = "#c2410c" if presentation.act is StepAction.SWAP else "#1d4ed8"
            c.create_line(
                cx1,
                y_bracket,
                cx1,
                y_bracket + 8,
                cx2,
                y_bracket + 8,
                cx2,
                y_bracket,
                width=2,
                fill=color,
            )
            label = "⇄ swap" if presentation.act is StepAction.SWAP else "✓ ok"
            c.create_text(
                (cx1 + cx2) / 2,
                y_bracket + 26,
                text=f"j={idx}, j+1={idx + 1} ({label})",
                font=("Consolas", 9, "bold"),
                fill=color,
            )

        self._update_caption(presentation)

        total_w = max(720, self.LEFT_X + n * (self.BAR_W + self.BAR_GAP) + 48)
        c.configure(scrollregion=(0, 0, total_w, self.CANVAS_H))

    def _update_caption(self, presentation: DataPresentation) -> None:
        self._caption_label.configure(text=presentation.caption)
        self._meta_label.configure(
            text=(
                f"i = {presentation.i}, j = {presentation.j}   |   "
                f"сравнений = {presentation.comparisons}   |   "
                f"обменов = {presentation.swaps}   |   "
                f"tick = {presentation.tick_count}"
            )
        )


class BubbleSortWindow(ttk.Frame, BaseWindow):
    """Окно визуализатора «Сортировка пузырьком» без доступа к Runtime."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)

        self._build_input_section()
        self._build_canvas_section()
        self._build_action_section()
        self._apply_initial_config(_INITIAL_CONFIG)

    def _build_input_section(self) -> None:
        frame = ttk.LabelFrame(self, text="Входной массив", padding=8)
        frame.grid(row=0, column=0, sticky="ew")
        frame.columnconfigure(1, weight=1)

        ttk.Label(frame, text="Пример:").grid(row=0, column=0, sticky="w")
        preset_names = tuple(PRESETS.keys())
        self._preset_var = tk.StringVar(master=self, value=preset_names[0])
        self.preset_box = ttk.Combobox(
            frame,
            state="readonly",
            textvariable=self._preset_var,
            values=preset_names,
        )
        self.preset_box.grid(row=0, column=1, padx=8, pady=(0, 6), sticky="ew")
        self.preset_box.bind("<<ComboboxSelected>>", self._on_preset_selected)

        ttk.Label(frame, text="Массив A:").grid(row=1, column=0, sticky="w")
        self._values_var = tk.StringVar(
            master=self, value=", ".join(map(str, DEFAULT_VALUES))
        )
        self.values_entry = ttk.Entry(frame, textvariable=self._values_var)
        self.values_entry.grid(row=1, column=1, padx=8, pady=(0, 6), sticky="ew")

        ttk.Label(frame, text="Режим:").grid(row=2, column=0, sticky="w")
        self._mode_var = tk.StringVar(
            master=self, value=_MODE_LABELS[CalculationMode.STEP_BY_STEP]
        )
        self.mode_box = ttk.Combobox(
            frame,
            state="readonly",
            textvariable=self._mode_var,
            values=tuple(_MODE_LABELS.values()),
        )
        self.mode_box.grid(row=2, column=1, padx=8, sticky="ew")

    def _build_canvas_section(self) -> None:
        self._canvas = _BubbleCanvas(self)
        self._canvas.grid(row=1, column=0, pady=(10, 6), sticky="ew")

        legend = ttk.Frame(self)
        legend.grid(row=2, column=0, sticky="w", pady=(0, 4))
        for color, text in (
            ("#ffd19a", "обмен (A[j] > A[j+1])"),
            ("#bfdbfe", "сравнение без обмена"),
            ("#b8f2b8", "отсортированная часть"),
        ):
            swatch = tk.Label(legend, width=2, background=color, relief="solid", bd=1)
            swatch.pack(side="left", padx=(0, 4))
            ttk.Label(legend, text=text).pack(side="left", padx=(0, 12))

        self._status = ttk.Label(self, font=("Segoe UI", 10))
        self._status.grid(row=3, column=0, sticky="w", pady=(2, 6))

    def _build_action_section(self) -> None:
        controls = ttk.Frame(self)
        controls.grid(row=4, column=0, pady=(4, 0))
        self.init_button = ttk.Button(controls, text="Начать")
        self.next_button = ttk.Button(controls, text="Следующий шаг")
        self.reset_button = ttk.Button(controls, text="Сброс")
        self.finish_button = ttk.Button(controls, text="Завершить")
        for col, button in enumerate(
            (self.init_button, self.next_button, self.reset_button, self.finish_button)
        ):
            button.grid(row=0, column=col, padx=5)

    def _on_preset_selected(self, _event: object) -> None:
        preset = PRESETS.get(self._preset_var.get())
        if preset is None:
            return
        self._values_var.set(", ".join(map(str, preset)))

    def _apply_initial_config(self, config: _InitialConfig) -> None:
        self.render_data(config.data)
        self.render_controls(config.controls)
        self.render_status(config.status)

    def read_start_input(self) -> StartInput:
        """Считывает и валидирует входной массив и режим."""

        values = parse_int_array(self._values_var.get())
        mode = _LABEL_TO_MODE[self._mode_var.get()]
        return StartInput(values=values, mode=mode)

    def render_data(self, presentation: DataPresentation) -> None:
        self._canvas.render(presentation)

    def render_controls(self, presentation: ControlsPresentation) -> None:
        self._set_button(self.init_button, presentation.show_init, True)
        self._set_button(
            self.next_button, presentation.show_next, presentation.next_enabled
        )
        self._set_button(self.reset_button, presentation.show_reset, True)
        self._set_button(self.finish_button, presentation.show_finish, True)
        entry_state = "normal" if presentation.inputs_enabled else "disabled"
        combo_state = "readonly" if presentation.inputs_enabled else "disabled"
        self.values_entry.configure(state=entry_state)
        self.preset_box.configure(state=combo_state)
        self.mode_box.configure(state=combo_state)

    def render_status(self, presentation: StatusPresentation) -> None:
        self._status.configure(text=presentation.text)

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message, parent=self)

    @staticmethod
    def _set_button(button: ttk.Button, visible: bool, enabled: bool) -> None:
        if visible:
            button.grid()
        else:
            button.grid_remove()
        button.state(["!disabled"] if enabled else ["disabled"])


__all__ = ["BubbleSortWindow", "parse_int_array"]
