"""Tkinter Window для сортировки пузырьком со столбиками и историей шагов."""

from __future__ import annotations

import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import (
    BubbleStepRecord,
    CalculationMode,
    ControlsPresentation,
    DataPresentation,
    StartInput,
    StatusPresentation,
)

INITIAL_VALUES = (5, 1, 4, 2, 8)


@dataclass(frozen=True, slots=True)
class _InitialWindowConfig:
    data: DataPresentation
    controls: ControlsPresentation
    status: StatusPresentation


_INITIAL_WINDOW_CONFIG = _InitialWindowConfig(
    data=DataPresentation(INITIAL_VALUES, None, len(INITIAL_VALUES), False, 0, 0, ()),
    controls=ControlsPresentation(True, True, False, False, False, False),
    status=StatusPresentation("Введите массив целых чисел и выберите режим"),
)


class _BubbleDataControl(ttk.Frame):
    CANVAS_W = 470
    CANVAS_H = 140

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.columnconfigure(0, weight=1)

        # 1. Столбчатая диаграмма
        self.canvas = tk.Canvas(
            self,
            width=self.CANVAS_W,
            height=self.CANVAS_H,
            bg="#ffffff",
            highlightthickness=1,
            highlightbackground="#cccccc",
        )
        self.canvas.grid(row=0, column=0, pady=(0, 4))

        self._legend = ttk.Label(
            self,
            text="Синий — не отсортирован | Оранжевый — сравнивается | Зелёный — на месте",
            foreground="#555555",
        )
        self._legend.grid(row=1, column=0, pady=(0, 6))

        # 2. Заголовок истории + кнопка скрытия
        header = ttk.Frame(self)
        header.grid(row=2, column=0, sticky="ew", pady=(2, 4))
        header.columnconfigure(0, weight=1)

        self._details = ttk.Label(header, font=("Segoe UI", 10, "bold"))
        self._details.grid(row=0, column=0, sticky="w")

        self._history_visible = True
        self._toggle_btn = ttk.Button(
            header, text="Скрыть историю", command=self._toggle_history
        )
        self._toggle_btn.grid(row=0, column=1, sticky="e")

        # 3. Скроллируемые карточки шагов
        self._history_container = ttk.Frame(self)
        self._history_container.grid(row=3, column=0, sticky="nsew")
        self._history_container.columnconfigure(0, weight=1)

        self._hist_canvas = tk.Canvas(
            self._history_container,
            width=470,
            height=210,
            bg="#f4f6f9",
            highlightthickness=1,
            highlightbackground="#cccccc",
        )
        self._scrollbar = ttk.Scrollbar(
            self._history_container, orient="vertical", command=self._hist_canvas.yview
        )
        self._hist_canvas.configure(yscrollcommand=self._scrollbar.set)

        self._hist_canvas.grid(row=0, column=0, sticky="nsew")
        self._scrollbar.grid(row=0, column=1, sticky="ns")

        self._cards_frame = ttk.Frame(self._hist_canvas)
        self._hist_canvas.create_window((0, 0), window=self._cards_frame, anchor="nw")
        self._cards_frame.bind(
            "<Configure>",
            lambda _e: self._hist_canvas.configure(
                scrollregion=self._hist_canvas.bbox("all")
            ),
        )
        self._hist_canvas.bind(
            "<MouseWheel>",
            lambda e: self._hist_canvas.yview_scroll(
                int(-1 * (e.delta / 120)), "units"
            ),
        )

    def _toggle_history(self) -> None:
        self._history_visible = not self._history_visible
        if self._history_visible:
            self._history_container.grid()
            self._toggle_btn.configure(text="Скрыть историю")
        else:
            self._history_container.grid_remove()
            self._toggle_btn.configure(text="Показать историю")

    def _draw_bars(self, presentation: DataPresentation) -> None:
        self.canvas.delete("all")
        values = presentation.values
        pair = set(presentation.compare_pair) if presentation.compare_pair else set()

        if not values:
            self.canvas.create_text(
                self.CANVAS_W // 2,
                self.CANVAS_H // 2,
                text="Массив пуст",
                fill="#666666",
                font=("Segoe UI", 11),
            )
            return

        n = len(values)
        pad_x = 24
        top_pad = 22
        bottom_pad = 20
        avail_w = self.CANVAS_W - 2 * pad_x
        avail_h = self.CANVAS_H - top_pad - bottom_pad
        gap = max(4, min(14, avail_w // (n * 4)))
        bar_w = max(12, (avail_w - gap * (n - 1)) // n)
        total_w = n * bar_w + (n - 1) * gap
        start_x = (self.CANVAS_W - total_w) // 2

        min_v = min(values)
        max_v = max(values)
        span = max(1, max_v - min(0, min_v))

        for idx, val in enumerate(values):
            x0 = start_x + idx * (bar_w + gap)
            x1 = x0 + bar_w
            norm = (val - min(0, min_v)) / span
            bar_h = max(14, int(norm * avail_h))
            y1 = self.CANVAS_H - bottom_pad
            y0 = y1 - bar_h

            if idx in pair:
                fill, outline = "#f39c12", "#d68910"
            elif idx >= presentation.sorted_from:
                fill, outline = "#27ae60", "#1e8449"
            else:
                fill, outline = "#2980b9", "#1f618d"

            self.canvas.create_rectangle(
                x0, y0, x1, y1, fill=fill, outline=outline, width=1.5
            )
            self.canvas.create_text(
                (x0 + x1) // 2,
                y0 - 9,
                text=str(val),
                font=("Consolas", 9, "bold"),
                fill="#222222",
            )
            self.canvas.create_text(
                (x0 + x1) // 2,
                y1 + 9,
                text=f"[{idx}]",
                font=("Consolas", 8),
                fill="#666666",
            )

    def _draw_step_card(self, parent: tk.Misc, rec: BubbleStepRecord) -> None:
        card = tk.Canvas(
            parent,
            width=446,
            height=90,
            bg="#ffffff",
            highlightthickness=1,
            highlightbackground="#b8c4d0",
        )
        card.pack(fill="x", padx=8, pady=4)

        # Заголовок шага
        card.create_rectangle(8, 6, 260, 26, fill="#d6eaf8", outline="#aed6f1")
        card.create_text(
            14,
            16,
            anchor="w",
            text=f"Шаг {rec.step_num}: сравниваем [{rec.left_idx}]={rec.left_val} и [{rec.right_idx}]={rec.right_val}",
            font=("Segoe UI", 9, "bold"),
            fill="#1b4f72",
        )

        # Визуальная полоска ячеек массива после шага
        n = len(rec.values_after)
        bar_x0, bar_y0 = 12, 32
        bar_w, bar_h = 420, 24
        cell_w = bar_w / max(1, n)

        for idx, val in enumerate(rec.values_after):
            x0 = bar_x0 + idx * cell_w
            x1 = x0 + cell_w
            if idx in (rec.left_idx, rec.right_idx):
                fill, outline = (
                    ("#f39c12", "#d68910") if rec.swapped else ("#5dade2", "#2e86c1")
                )
            elif idx >= rec.sorted_from:
                fill, outline = "#27ae60", "#1e8449"
            else:
                fill, outline = "#2980b9", "#1f618d"

            card.create_rectangle(
                x0, bar_y0, x1, bar_y0 + bar_h, fill=fill, outline=outline, width=1.2
            )
            card.create_text(
                (x0 + x1) / 2,
                bar_y0 + bar_h / 2,
                text=str(val),
                fill="#ffffff",
                font=("Consolas", 9, "bold"),
            )

        # Подпись сравнения и результат действия
        op_sign = ">" if rec.swapped else "≤"
        card.create_text(
            14,
            71,
            anchor="w",
            text=f"Условие: {rec.left_val} {op_sign} {rec.right_val}",
            font=("Consolas", 9, "bold"),
            fill="#222222",
        )

        if rec.swapped:
            badge_text = f"Обмен: {rec.left_val} ↔ {rec.right_val}"
            badge_bg, badge_border, badge_fg = "#fef5e7", "#f39c12", "#9c640c"
        else:
            badge_text = "Без обмена"
            badge_bg, badge_border, badge_fg = "#eafaf1", "#27ae60", "#1e8449"

        card.create_rectangle(240, 61, 434, 82, fill=badge_bg, outline=badge_border)
        card.create_text(
            337,
            71,
            text=badge_text,
            font=("Segoe UI", 9, "bold"),
            fill=badge_fg,
        )

    def render(self, presentation: DataPresentation) -> None:
        self._draw_bars(presentation)
        self._details.configure(
            text=(
                f"Сравнений: {presentation.tick_count}  |  "
                f"Обменов: {presentation.swaps_count}"
            )
        )

        for child in self._cards_frame.winfo_children():
            child.destroy()

        if not presentation.history:
            ttk.Label(
                self._cards_frame,
                text="История сравнений появится после запуска сортировки",
                foreground="#666666",
                padding=16,
            ).pack()
        else:
            for rec in presentation.history:
                self._draw_step_card(self._cards_frame, rec)

        self._cards_frame.update_idletasks()
        self._hist_canvas.configure(scrollregion=self._hist_canvas.bbox("all"))
        self._hist_canvas.yview_moveto(1.0)


class BubbleSortWindow(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)

        self._build_input_section(_INITIAL_WINDOW_CONFIG.data.values)
        self._build_presentation_section()
        self._build_action_section()
        self._apply_initial_config(_INITIAL_WINDOW_CONFIG)

    def _build_input_section(self, values: tuple[int, ...]) -> None:
        input_frame = ttk.Frame(self)
        input_frame.grid(row=0, column=0, sticky="ew")
        input_frame.columnconfigure(1, weight=1)

        ttk.Label(input_frame, text="Массив:").grid(row=0, column=0, sticky="w")
        self._values = tk.StringVar(
            master=self,
            value=", ".join(map(str, values)),
        )
        self.values_entry = ttk.Entry(input_frame, textvariable=self._values)
        self.values_entry.grid(row=0, column=1, padx=8, sticky="ew")

        ttk.Label(input_frame, text="Режим:").grid(row=1, column=0, sticky="w")
        self._mode = tk.StringVar(
            master=self,
            value=CalculationMode.STEP_BY_STEP.value,
        )
        self.mode_box = ttk.Combobox(
            input_frame,
            state="readonly",
            textvariable=self._mode,
            values=tuple(mode.value for mode in CalculationMode),
        )
        self.mode_box.grid(row=1, column=1, padx=8, pady=(6, 0), sticky="ew")

    def _build_presentation_section(self) -> None:
        self._data_control = _BubbleDataControl(self)
        self._data_control.grid(row=1, column=0, pady=(12, 0), sticky="ew")
        self._status = ttk.Label(self)
        self._status.grid(row=2, column=0, pady=6)

    def _build_action_section(self) -> None:
        controls = ttk.Frame(self)
        controls.grid(row=3, column=0, pady=(4, 0))
        self.init_button = ttk.Button(controls, text="Начать")
        self.next_button = ttk.Button(controls, text="Следующий шаг")
        self.reset_button = ttk.Button(controls, text="Сброс")
        self.finish_button = ttk.Button(controls, text="Завершить")
        for column, button in enumerate(
            (
                self.init_button,
                self.next_button,
                self.reset_button,
                self.finish_button,
            )
        ):
            button.grid(row=0, column=column, padx=4)

    def _apply_initial_config(self, config: _InitialWindowConfig) -> None:
        self.render_data(config.data)
        self.render_controls(config.controls)
        self.render_status(config.status)

    def read_start_input(self) -> StartInput:
        tokens = self._values.get().replace(",", " ").split()
        parsed: list[int] = []
        for token in tokens:
            try:
                parsed.append(int(token))
            except ValueError as exc:
                raise ValueError(
                    f"Элемент «{token}» не является целым числом. Введите целые числа через пробел или запятую."
                ) from exc
        return StartInput(
            values=tuple(parsed),
            mode=CalculationMode(self._mode.get()),
        )

    def render_data(self, presentation: DataPresentation) -> None:
        self._data_control.render(presentation)

    def render_controls(self, presentation: ControlsPresentation) -> None:
        self._set_button(self.init_button, presentation.show_init, True)
        self._set_button(
            self.next_button,
            presentation.show_next,
            presentation.next_enabled,
        )
        self._set_button(self.reset_button, presentation.show_reset, True)
        self._set_button(self.finish_button, presentation.show_finish, True)
        self.values_entry.configure(
            state="normal" if presentation.mode_enabled else "disabled"
        )
        self.mode_box.configure(
            state="readonly" if presentation.mode_enabled else "disabled"
        )

    def render_status(self, presentation: StatusPresentation) -> None:
        self._status.configure(text=presentation.text)

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror("Ошибка ввода данных", error.message, parent=self)

    @staticmethod
    def _set_button(button: ttk.Button, visible: bool, enabled: bool) -> None:
        if visible:
            button.grid()
        else:
            button.grid_remove()
        button.state(["!disabled"] if enabled else ["disabled"])


__all__ = ["BubbleSortWindow"]
