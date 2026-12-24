"""Tkinter Window для построения двоичного кода числа с историей делений."""

from __future__ import annotations

import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import (
    BinaryStepRecord,
    CalculationMode,
    ControlsPresentation,
    DataPresentation,
    StartInput,
    StatusPresentation,
)

INITIAL_NUMBER = 25


@dataclass(frozen=True, slots=True)
class _InitialWindowConfig:
    data: DataPresentation
    controls: ControlsPresentation
    status: StatusPresentation


_INITIAL_WINDOW_CONFIG = _InitialWindowConfig(
    data=DataPresentation(INITIAL_NUMBER, INITIAL_NUMBER, None, (), 0, ()),
    controls=ControlsPresentation(True, True, False, False, False, False),
    status=StatusPresentation("Введите целое неотрицательное число и выберите режим"),
)


class _BinaryHistoryControl(ttk.Frame):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.columnconfigure(0, weight=1)

        header = ttk.Frame(self)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        header.columnconfigure(0, weight=1)

        self._summary = ttk.Label(header, font=("Consolas", 12, "bold"))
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

    def _draw_step_card(
        self, parent: tk.Misc, rec: BinaryStepRecord, prefix_bits: tuple[int, ...]
    ) -> None:
        card = tk.Canvas(
            parent,
            width=446,
            height=96,
            bg="#ffffff",
            highlightthickness=1,
            highlightbackground="#b8c4d0",
        )
        card.pack(fill="x", padx=8, pady=5)

        card.create_rectangle(8, 6, 200, 26, fill="#d6eaf8", outline="#aed6f1")
        card.create_text(
            14,
            16,
            anchor="w",
            text=f"Шаг {rec.step_num}: делим {rec.dividend} на 2",
            font=("Segoe UI", 9, "bold"),
            fill="#1b4f72",
        )

        bar_x0, bar_y0 = 12, 32
        bar_w, bar_h = 420, 26
        is_final = rec.quotient == 0
        block_fill = "#27ae60" if is_final else "#2980b9"
        block_outline = "#1e8449" if is_final else "#1f618d"

        if rec.dividend == 0:
            card.create_rectangle(
                bar_x0,
                bar_y0,
                bar_x0 + bar_w,
                bar_y0 + bar_h,
                fill="#27ae60",
                outline="#1e8449",
                width=1.5,
            )
            card.create_text(
                bar_x0 + bar_w // 2,
                bar_y0 + bar_h // 2,
                text="0",
                fill="#ffffff",
                font=("Consolas", 10, "bold"),
            )
        else:
            rem_w = 48 if rec.bit == 1 else 0
            q_total_w = bar_w - rem_w
            half_w = q_total_w // 2

            for idx in range(2):
                x0 = bar_x0 + idx * half_w
                x1 = bar_x0 + q_total_w if idx == 1 else x0 + half_w
                card.create_rectangle(
                    x0,
                    bar_y0,
                    x1,
                    bar_y0 + bar_h,
                    fill=block_fill,
                    outline=block_outline,
                    width=1.5,
                )
                card.create_text(
                    (x0 + x1) // 2,
                    bar_y0 + bar_h // 2,
                    text=str(rec.quotient),
                    fill="#ffffff",
                    font=("Consolas", 10, "bold"),
                )

            if rec.bit == 1:
                x0 = bar_x0 + q_total_w
                x1 = bar_x0 + bar_w
                card.create_rectangle(
                    x0,
                    bar_y0,
                    x1,
                    bar_y0 + bar_h,
                    fill="#f39c12",
                    outline="#d68910",
                    width=1.5,
                )
                card.create_text(
                    (x0 + x1) // 2,
                    bar_y0 + bar_h // 2,
                    text="1",
                    fill="#ffffff",
                    font=("Consolas", 10, "bold"),
                )

        card.create_text(
            14,
            74,
            anchor="w",
            text=f"{rec.dividend} = 2 × {rec.quotient} + {rec.bit}",
            font=("Consolas", 10, "bold"),
            fill="#222222",
        )

        bits_str = "".join(map(str, prefix_bits))
        badge_bg = "#eafaf1" if is_final else "#fef5e7"
        badge_border = "#27ae60" if is_final else "#f39c12"
        badge_fg = "#1e8449" if is_final else "#9c640c"
        badge_text = f"Бит: {rec.bit}  →  Код: {bits_str}"

        card.create_rectangle(218, 63, 434, 86, fill=badge_bg, outline=badge_border)
        card.create_text(
            326,
            74,
            text=badge_text,
            font=("Consolas", 9, "bold"),
            fill=badge_fg,
        )

    def render(self, presentation: DataPresentation) -> None:
        bits_str = "".join(map(str, presentation.bits)) if presentation.bits else "—"
        self._summary.configure(
            text=f"Код: {bits_str}  |  Частное: {presentation.current}"
        )

        for child in self._cards_frame.winfo_children():
            child.destroy()

        if not presentation.history:
            ttk.Label(
                self._cards_frame,
                text="История делений появится после запуска алгоритма",
                foreground="#666666",
                padding=20,
            ).pack()
        else:
            acc_bits: list[int] = []
            for rec in presentation.history:
                acc_bits.insert(0, rec.bit)
                self._draw_step_card(self._cards_frame, rec, tuple(acc_bits))

        self._cards_frame.update_idletasks()
        self._canvas.configure(scrollregion=self._canvas.bbox("all"))
        self._canvas.yview_moveto(1.0)


class BinaryCodeWindow(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)

        self._build_input_section(INITIAL_NUMBER)
        self._build_presentation_section()
        self._build_action_section()
        self._apply_initial_config(_INITIAL_WINDOW_CONFIG)

    def _build_input_section(self, number: int) -> None:
        input_frame = ttk.Frame(self)
        input_frame.grid(row=0, column=0, sticky="ew")
        input_frame.columnconfigure(1, weight=1)

        ttk.Label(input_frame, text="Число (N ≥ 0):").grid(row=0, column=0, sticky="w")
        self._number_var = tk.StringVar(master=self, value=str(number))
        self.number_entry = ttk.Entry(input_frame, textvariable=self._number_var)
        self.number_entry.grid(row=0, column=1, padx=8, sticky="ew")

        ttk.Label(input_frame, text="Режим:").grid(
            row=1, column=0, sticky="w", pady=(6, 0)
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
        self.mode_box.grid(row=1, column=1, padx=8, pady=(6, 0), sticky="ew")

    def _build_presentation_section(self) -> None:
        self._data_control = _BinaryHistoryControl(self)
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
        raw = self._number_var.get().strip()
        if not raw:
            raise ValueError("Поле числа не должно быть пустым. Введите целое число.")
        try:
            val = int(raw)
        except ValueError as exc:
            raise ValueError(
                f"Значение «{raw}» не является целым числом. Введите целое неотрицательное число."
            ) from exc
        if val < 0:
            raise ValueError(
                f"Число {val} отрицательное. Введите целое неотрицательное число (N ≥ 0)."
            )
        return StartInput(
            number=val,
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
        self.number_entry.configure(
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


__all__ = ["BinaryCodeWindow"]
