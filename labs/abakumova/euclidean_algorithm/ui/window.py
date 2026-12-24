"""Tkinter Window для алгоритма Евклида с визуализацией истории делений."""

from __future__ import annotations

import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import (
    CalculationMode,
    ControlsPresentation,
    DataPresentation,
    EuclidStepRecord,
    StartInput,
    StatusPresentation,
)

INITIAL_A = 48
INITIAL_B = 18


@dataclass(frozen=True, slots=True)
class _InitialWindowConfig:
    data: DataPresentation
    controls: ControlsPresentation
    status: StatusPresentation


_INITIAL_WINDOW_CONFIG = _InitialWindowConfig(
    data=DataPresentation(INITIAL_A, INITIAL_B, None, None, 0, ()),
    controls=ControlsPresentation(True, True, False, False, False, False),
    status=StatusPresentation("Введите два целых числа и выберите режим"),
)


class _EuclidHistoryControl(ttk.Frame):
    """Отображает текущее состояние, кнопку скрытия и скроллируемые карточки шагов."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.columnconfigure(0, weight=1)

        header = ttk.Frame(self)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        header.columnconfigure(0, weight=1)

        self._summary = ttk.Label(header, font=("Segoe UI", 11, "bold"))
        self._summary.grid(row=0, column=0, sticky="w")

        self._history_visible = True
        self._toggle_btn = ttk.Button(
            header, text="Скрыть историю", command=self._toggle_history
        )
        self._toggle_btn.grid(row=0, column=1, sticky="e")

        self._history_container = ttk.Frame(self)
        self._history_container.grid(row=1, column=0, sticky="nsew")
        self._history_container.columnconfigure(0, weight=1)

        self._canvas = tk.Canvas(
            self._history_container,
            width=470,
            height=260,
            bg="#f4f6f9",
            highlightthickness=1,
            highlightbackground="#cccccc",
        )
        self._scrollbar = ttk.Scrollbar(
            self._history_container, orient="vertical", command=self._canvas.yview
        )
        self._canvas.configure(yscrollcommand=self._scrollbar.set)

        self._canvas.grid(row=0, column=0, sticky="nsew")
        self._scrollbar.grid(row=0, column=1, sticky="ns")

        self._cards_frame = ttk.Frame(self._canvas)
        self._canvas_window = self._canvas.create_window(
            (0, 0), window=self._cards_frame, anchor="nw"
        )
        self._cards_frame.bind(
            "<Configure>",
            lambda _e: self._canvas.configure(scrollregion=self._canvas.bbox("all")),
        )
        self._canvas.bind(
            "<MouseWheel>",
            lambda e: self._canvas.yview_scroll(int(-1 * (e.delta / 120)), "units"),
        )

    def _toggle_history(self) -> None:
        self._history_visible = not self._history_visible
        if self._history_visible:
            self._history_container.grid()
            self._toggle_btn.configure(text="Скрыть историю")
        else:
            self._history_container.grid_remove()
            self._toggle_btn.configure(text="Показать историю")

    def _draw_step_card(self, parent: tk.Misc, rec: EuclidStepRecord) -> None:
        card = tk.Canvas(
            parent,
            width=446,
            height=96,
            bg="#ffffff",
            highlightthickness=1,
            highlightbackground="#b8c4d0",
        )
        card.pack(fill="x", padx=8, pady=5)

        # Заголовок шага
        card.create_rectangle(8, 6, 200, 26, fill="#d6eaf8", outline="#aed6f1")
        card.create_text(
            14,
            16,
            anchor="w",
            text=f"Шаг {rec.step_num}: делим {rec.dividend} на {rec.divisor}",
            font=("Segoe UI", 9, "bold"),
            fill="#1b4f72",
        )

        # Визуальная полоска отрезков
        bar_x0, bar_y0 = 12, 32
        bar_w, bar_h = 420, 26
        total = max(1, rec.dividend)
        cur_x = bar_x0

        is_final = rec.remainder == 0
        block_fill = "#27ae60" if is_final else "#2980b9"
        block_outline = "#1e8449" if is_final else "#1f618d"

        # Ограничиваем число отрисовываемых сегментов, если частное слишком большое
        max_segments = 8
        if rec.quotient <= max_segments:
            for _ in range(rec.quotient):
                w = max(24, int(bar_w * (rec.divisor / total)))
                if cur_x + w > bar_x0 + bar_w:
                    w = bar_x0 + bar_w - cur_x
                card.create_rectangle(
                    cur_x,
                    bar_y0,
                    cur_x + w,
                    bar_y0 + bar_h,
                    fill=block_fill,
                    outline=block_outline,
                    width=1.5,
                )
                card.create_text(
                    cur_x + w // 2,
                    bar_y0 + bar_h // 2,
                    text=str(rec.divisor),
                    fill="#ffffff",
                    font=("Consolas", 10, "bold"),
                )
                cur_x += w
        else:
            rem_w = (
                max(36, int(bar_w * (rec.remainder / total)))
                if rec.remainder > 0
                else 0
            )
            w = bar_w - rem_w
            card.create_rectangle(
                cur_x,
                bar_y0,
                cur_x + w,
                bar_y0 + bar_h,
                fill=block_fill,
                outline=block_outline,
                width=1.5,
            )
            card.create_text(
                cur_x + w // 2,
                bar_y0 + bar_h // 2,
                text=f"{rec.quotient} × {rec.divisor}",
                fill="#ffffff",
                font=("Consolas", 10, "bold"),
            )
            cur_x += w

        if rec.remainder > 0:
            rem_w = max(32, bar_x0 + bar_w - cur_x)
            card.create_rectangle(
                cur_x,
                bar_y0,
                cur_x + rem_w,
                bar_y0 + bar_h,
                fill="#f39c12",
                outline="#d68910",
                width=1.5,
            )
            card.create_text(
                cur_x + rem_w // 2,
                bar_y0 + bar_h // 2,
                text=str(rec.remainder),
                fill="#ffffff",
                font=("Consolas", 10, "bold"),
            )

        # Формула деления
        card.create_text(
            14,
            74,
            anchor="w",
            text=f"{rec.dividend} = {rec.quotient} × {rec.divisor} + {rec.remainder}",
            font=("Consolas", 10, "bold"),
            fill="#222222",
        )

        # Плашка новой пары или результата
        if rec.remainder > 0:
            badge_text = f"Новая пара: {rec.divisor} и {rec.remainder}"
            badge_bg = "#fef5e7"
            badge_border = "#f39c12"
            badge_fg = "#9c640c"
        else:
            badge_text = f"Остаток 0 → НОД = {rec.divisor}"
            badge_bg = "#eafaf1"
            badge_border = "#27ae60"
            badge_fg = "#1e8449"

        card.create_rectangle(230, 63, 434, 86, fill=badge_bg, outline=badge_border)
        card.create_text(
            332,
            74,
            text=badge_text,
            font=("Segoe UI", 9, "bold"),
            fill=badge_fg,
        )

    def render(self, presentation: DataPresentation) -> None:
        gcd_text = (
            f"НОД = {presentation.gcd}"
            if presentation.gcd is not None
            else f"Текущая пара: ({presentation.a}, {presentation.b})"
        )
        self._summary.configure(
            text=f"{gcd_text}   |   Шагов: {presentation.tick_count}"
        )

        for child in self._cards_frame.winfo_children():
            child.destroy()

        if not presentation.history:
            ttk.Label(
                self._cards_frame,
                text="История операций появится после запуска алгоритма",
                foreground="#666666",
                padding=20,
            ).pack()
        else:
            for rec in presentation.history:
                self._draw_step_card(self._cards_frame, rec)

        self._cards_frame.update_idletasks()
        self._canvas.configure(scrollregion=self._canvas.bbox("all"))
        self._canvas.yview_moveto(1.0)


class EuclideanWindow(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)

        self._build_input_section(INITIAL_A, INITIAL_B)
        self._build_presentation_section()
        self._build_action_section()
        self._apply_initial_config(_INITIAL_WINDOW_CONFIG)

    def _build_input_section(self, a: int, b: int) -> None:
        input_frame = ttk.Frame(self)
        input_frame.grid(row=0, column=0, sticky="ew")
        input_frame.columnconfigure(1, weight=1)

        ttk.Label(input_frame, text="Число A:").grid(row=0, column=0, sticky="w")
        self._a_var = tk.StringVar(master=self, value=str(a))
        self.a_entry = ttk.Entry(input_frame, textvariable=self._a_var)
        self.a_entry.grid(row=0, column=1, padx=8, sticky="ew")

        ttk.Label(input_frame, text="Число B:").grid(
            row=1, column=0, sticky="w", pady=(6, 0)
        )
        self._b_var = tk.StringVar(master=self, value=str(b))
        self.b_entry = ttk.Entry(input_frame, textvariable=self._b_var)
        self.b_entry.grid(row=1, column=1, padx=8, pady=(6, 0), sticky="ew")

        ttk.Label(input_frame, text="Режим:").grid(
            row=2, column=0, sticky="w", pady=(6, 0)
        )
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
        self.mode_box.grid(row=2, column=1, padx=8, pady=(6, 0), sticky="ew")

    def _build_presentation_section(self) -> None:
        self._data_control = _EuclidHistoryControl(self)
        self._data_control.grid(row=1, column=0, pady=(14, 0), sticky="ew")
        self._status = ttk.Label(self)
        self._status.grid(row=2, column=0, pady=8)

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
        raw_a = self._a_var.get().strip()
        raw_b = self._b_var.get().strip()
        if not raw_a:
            raise ValueError("Поле «Число A» не должно быть пустым. Введите целое число.")
        if not raw_b:
            raise ValueError("Поле «Число B» не должно быть пустым. Введите целое число.")
        try:
            a_val = int(raw_a)
        except ValueError as exc:
            raise ValueError(
                f"Значение «{raw_a}» в поле A не является целым числом."
            ) from exc
        try:
            b_val = int(raw_b)
        except ValueError as exc:
            raise ValueError(
                f"Значение «{raw_b}» в поле B не является целым числом."
            ) from exc
        return StartInput(
            a=a_val,
            b=b_val,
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
        entry_state = "normal" if presentation.mode_enabled else "disabled"
        self.a_entry.configure(state=entry_state)
        self.b_entry.configure(state=entry_state)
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


__all__ = ["EuclideanWindow"]
