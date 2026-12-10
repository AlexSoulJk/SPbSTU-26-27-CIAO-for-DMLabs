"""Tkinter Window для визуализации алгоритма «Решето Эратосфена»."""

from __future__ import annotations

import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import (
    ControlsPresentation,
    DataPresentation,
    ExecutionMode,
    StartInput,
    StatusPresentation,
)

DEFAULT_N = 30
MAX_N = 200


@dataclass(frozen=True, slots=True)
class _InitialWindowConfig:
    data: DataPresentation
    controls: ControlsPresentation
    status: StatusPresentation


_INITIAL_CONFIG = _InitialWindowConfig(
    data=DataPresentation(
        n=0,
        remaining=(),
        primes=(),
        crossed=(),
        current_x=None,
        last_y=None,
        last_crossed=(),
        step_count=0,
        outer_ticks=0,
        inner_ticks=0,
        tick_count=0,
        history=(),
        completed=False,
    ),
    controls=ControlsPresentation(
        show_init=True,
        inputs_enabled=True,
        show_next=False,
        next_enabled=False,
        show_reset=False,
        reset_enabled=False,
        show_finish=False,
        finish_enabled=False,
    ),
    status=StatusPresentation(
        "Введите натуральное число n > 1, выберите режим и нажмите «Начать»"
    ),
)


class _SieveGridVisualizer(ttk.LabelFrame):
    """Отображает сетку чисел {2..n} с подсветкой простых и вычеркнутых."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, text="Сетка Решета Эратосфена (2..n)", padding=8)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self._build_legend()

        self._canvas = tk.Canvas(
            self,
            height=190,
            bg="#FAFAFA",
            highlightthickness=1,
            highlightbackground="#D0D7DE",
        )
        self._canvas.grid(row=1, column=0, sticky="nsew")

        self._yscroll = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self._canvas.yview,
        )
        self._yscroll.grid(row=1, column=1, sticky="ns")
        self._canvas.configure(yscrollcommand=self._yscroll.set)

        self._last_data: DataPresentation | None = None
        self._canvas.bind("<Configure>", self._on_resize)

    def _build_legend(self) -> None:
        legend = ttk.Frame(self)
        legend.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 6))

        items = (
            ("#E3F2FD", "#1E88E5", "В множестве B"),
            ("#A5D6A7", "#2E7D32", "Текущее x"),
            ("#E8F5E9", "#43A047", "Простые"),
            ("#FFF3E0", "#FB8C00", "Вычеркнуто сейчас"),
            ("#F3F4F6", "#9CA3AF", "Вычеркнуто ранее"),
        )
        for fill, border, caption in items:
            swatch = tk.Canvas(
                legend,
                width=14,
                height=14,
                highlightthickness=0,
            )
            swatch.create_rectangle(1, 1, 13, 13, fill=fill, outline=border, width=1.5)
            swatch.pack(side="left", padx=(0, 4))
            ttk.Label(legend, text=caption, font=("Segoe UI", 8)).pack(
                side="left",
                padx=(0, 12),
            )

    def _on_resize(self, _event: tk.Event[tk.Canvas]) -> None:
        if self._last_data is not None:
            self._redraw(self._last_data)

    def render(self, data: DataPresentation) -> None:
        self._last_data = data
        self._redraw(data)

    def _redraw(self, data: DataPresentation) -> None:
        self._canvas.delete("all")
        width = max(self._canvas.winfo_width(), 640)

        if data.n < 2:
            self._canvas.create_text(
                width / 2,
                95,
                text="Введите число n > 1 и нажмите «Начать»",
                fill="#6E7781",
                font=("Segoe UI", 10),
            )
            self._canvas.configure(scrollregion=(0, 0, width, 190))
            return

        primes_set = set(data.primes)
        crossed_set = set(data.crossed)
        last_crossed_set = set(data.last_crossed)

        cell_w = 46
        cell_h = 32
        gap = 6
        pad = 12
        cols = max(1, (width - 2 * pad + gap) // (cell_w + gap))

        total_rows = ((data.n - 1) + cols - 1) // cols
        for num in range(2, data.n + 1):
            idx = num - 2
            row, col = divmod(idx, cols)
            x1 = pad + col * (cell_w + gap)
            y1 = pad + row * (cell_h + gap)
            x2 = x1 + cell_w
            y2 = y1 + cell_h

            strike = False
            if num == data.current_x:
                fill, outline, text_fill, border_w = "#A5D6A7", "#2E7D32", "#1B5E20", 2.5
            elif num in primes_set:
                fill, outline, text_fill, border_w = "#E8F5E9", "#43A047", "#1B5E20", 2.0
            elif num in last_crossed_set:
                fill, outline, text_fill, border_w = "#FFF3E0", "#FB8C00", "#E65100", 2.0
                strike = True
            elif num in crossed_set:
                fill, outline, text_fill, border_w = "#F3F4F6", "#D0D7DE", "#9CA3AF", 1.0
                strike = True
            else:
                fill, outline, text_fill, border_w = "#E3F2FD", "#1E88E5", "#0D47A1", 1.5

            self._canvas.create_rectangle(
                x1,
                y1,
                x2,
                y2,
                fill=fill,
                outline=outline,
                width=border_w,
            )
            self._canvas.create_text(
                (x1 + x2) / 2,
                (y1 + y2) / 2,
                text=str(num),
                font=("Consolas", 10, "bold"),
                fill=text_fill,
            )
            if strike:
                line_color = "#E65100" if num in last_crossed_set else "#9CA3AF"
                self._canvas.create_line(
                    x1 + 6,
                    y2 - 6,
                    x2 - 6,
                    y1 + 6,
                    fill=line_color,
                    width=1.5,
                )

        total_height = max(pad * 2 + total_rows * (cell_h + gap) - gap, 190)
        self._canvas.configure(scrollregion=(0, 0, width, total_height))


class EratosthenesWindow(ttk.Frame, BaseWindow):
    """Окно визуализации «Решета Эратосфена» без прямого доступа к Runtime."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        self.rowconfigure(3, weight=1)

        self._build_input_section()
        self._build_metrics_section()
        self._build_grid_section()
        self._build_history_section()
        self._build_footer_section()
        self._apply_initial_config(_INITIAL_CONFIG)

    def _build_input_section(self) -> None:
        frame = ttk.LabelFrame(self, text="Параметры запуска", padding=8)
        frame.grid(row=0, column=0, sticky="ew")
        frame.columnconfigure(1, weight=1)
        frame.columnconfigure(3, weight=2)

        ttk.Label(frame, text=f"Граница n (2..{MAX_N}):").grid(
            row=0,
            column=0,
            sticky="w",
        )
        self._n_var = tk.StringVar(master=self, value=str(DEFAULT_N))
        self.n_entry = ttk.Entry(frame, textvariable=self._n_var, width=10)
        self.n_entry.grid(row=0, column=1, padx=(8, 16), sticky="ew")

        ttk.Label(frame, text="Режим:").grid(row=0, column=2, sticky="w")
        self._mode_var = tk.StringVar(
            master=self,
            value=ExecutionMode.STEP_BY_STEP.value,
        )
        self.mode_box = ttk.Combobox(
            frame,
            state="readonly",
            textvariable=self._mode_var,
            values=tuple(mode.value for mode in ExecutionMode),
            width=18,
        )
        self.mode_box.grid(row=0, column=3, padx=(8, 0), sticky="ew")

    def _build_metrics_section(self) -> None:
        frame = ttk.LabelFrame(self, text="Текущее состояние автомата", padding=8)
        frame.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        for col in range(5):
            frame.columnconfigure(col, weight=1)

        self._x_label = ttk.Label(frame, font=("Segoe UI", 10, "bold"))
        self._b_label = ttk.Label(frame, font=("Segoe UI", 10))
        self._primes_label = ttk.Label(frame, font=("Segoe UI", 10, "bold"))
        self._step_label = ttk.Label(frame, font=("Segoe UI", 10))
        self._tick_label = ttk.Label(frame, font=("Segoe UI", 10, "bold"))

        self._x_label.grid(row=0, column=0, sticky="w", padx=4)
        self._b_label.grid(row=0, column=1, sticky="w", padx=4)
        self._primes_label.grid(row=0, column=2, sticky="w", padx=4)
        self._step_label.grid(row=0, column=3, sticky="w", padx=4)
        self._tick_label.grid(row=0, column=4, sticky="w", padx=4)

    def _build_grid_section(self) -> None:
        self._grid_view = _SieveGridVisualizer(self)
        self._grid_view.grid(row=2, column=0, sticky="nsew", pady=(10, 0))

    def _build_history_section(self) -> None:
        frame = ttk.LabelFrame(
            self,
            text="История шагов (найденные простые x и вычёркивания)",
            padding=8,
        )
        frame.grid(row=3, column=0, sticky="nsew", pady=(10, 0))
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)

        self._history_list = tk.Listbox(
            frame,
            height=6,
            font=("Consolas", 10),
            activestyle="none",
        )
        self._history_list.grid(row=0, column=0, sticky="nsew")

        yscroll = ttk.Scrollbar(
            frame,
            orient="vertical",
            command=self._history_list.yview,
        )
        yscroll.grid(row=0, column=1, sticky="ns")
        self._history_list.configure(yscrollcommand=yscroll.set)

    def _build_footer_section(self) -> None:
        self._status = ttk.Label(self, anchor="center")
        self._status.grid(row=4, column=0, sticky="ew", pady=(10, 6))

        controls = ttk.Frame(self)
        controls.grid(row=5, column=0)
        self.init_button = ttk.Button(controls, text="Начать")
        self.next_button = ttk.Button(controls, text="Следующий шаг")
        self.reset_button = ttk.Button(controls, text="Сброс")
        self.finish_button = ttk.Button(controls, text="Завершить")

        for col, button in enumerate(
            (
                self.init_button,
                self.next_button,
                self.reset_button,
                self.finish_button,
            )
        ):
            button.grid(row=0, column=col, padx=4)

    def _apply_initial_config(self, config: _InitialWindowConfig) -> None:
        self.render_data(config.data)
        self.render_controls(config.controls)
        self.render_status(config.status)

    def read_start_input(self) -> StartInput:
        raw = self._n_var.get().strip()
        try:
            n = int(raw)
        except ValueError as exc:
            raise ValueError("Граница n должна быть целым числом.") from exc

        if n < 2 or n > MAX_N:
            raise ValueError(f"Число n должно быть в диапазоне от 2 до {MAX_N}.")

        return StartInput(n=n, mode=ExecutionMode(self._mode_var.get()))

    def render_data(self, presentation: DataPresentation) -> None:
        x_text = "—" if presentation.current_x is None else str(presentation.current_x)
        b_text = "—" if presentation.n < 2 else str(len(presentation.remaining))

        self._x_label.configure(text=f"x = {x_text}")
        self._b_label.configure(text=f"|B| = {b_text}")
        self._primes_label.configure(text=f"Простых: {len(presentation.primes)}")
        self._step_label.configure(text=f"Шагов: {presentation.step_count}")
        self._tick_label.configure(text=f"Проверок (tick): {presentation.tick_count}")

        self._grid_view.render(presentation)

        self._history_list.delete(0, tk.END)
        for rec in presentation.history:
            if rec.newly_crossed:
                crossed_str = ", ".join(map(str, rec.newly_crossed))
            else:
                crossed_str = "нет новых"
            self._history_list.insert(
                tk.END,
                f"Шаг {rec.step_index}: x = {rec.prime} | вычеркнуто: {crossed_str}",
            )
        if presentation.completed:
            primes_str = ", ".join(map(str, presentation.primes))
            self._history_list.insert(
                tk.END,
                (
                    f"Итог ({len(presentation.primes)} шт.): [{primes_str}] "
                    f"| tick = {presentation.tick_count} "
                    f"(внешн. {presentation.outer_ticks} + внутр. {presentation.inner_ticks})"
                ),
            )
        if self._history_list.size() > 0:
            self._history_list.see(tk.END)

    def render_controls(self, presentation: ControlsPresentation) -> None:
        self._set_button(self.init_button, presentation.show_init, True)
        self._set_button(
            self.next_button,
            presentation.show_next,
            presentation.next_enabled,
        )
        self._set_button(
            self.reset_button,
            presentation.show_reset,
            presentation.reset_enabled,
        )
        self._set_button(
            self.finish_button,
            presentation.show_finish,
            presentation.finish_enabled,
        )
        self.n_entry.configure(
            state="normal" if presentation.inputs_enabled else "disabled"
        )
        self.mode_box.configure(
            state="readonly" if presentation.inputs_enabled else "disabled"
        )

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


__all__ = ["EratosthenesWindow"]