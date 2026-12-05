"""Tkinter Window для визуализации перечисления подмножеств N."""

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
    Subset,
)

DEFAULT_BATCH_STEPS = 5
MAX_BATCH_STEPS = 200


def _format_subset(subset: Subset | None) -> str:
    if subset is None:
        return "—"
    if not subset:
        return "{}"
    return "{" + ", ".join(map(str, subset)) + "}"


@dataclass(frozen=True, slots=True)
class _InitialWindowConfig:
    data: DataPresentation
    controls: ControlsPresentation
    status: StatusPresentation


_INITIAL_CONFIG = _InitialWindowConfig(
    data=DataPresentation(
        n=0,
        queue=(),
        extracted=None,
        current=None,
        history=(),
        step_count=0,
        n_incremented=False,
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
    status=StatusPresentation("Выберите режим и нажмите «Начать»"),
)


class _QueueVisualizer(ttk.LabelFrame):
    """Отображает очередь Q на Canvas с горизонтальной прокруткой."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, text="Очередь Q (HEAD -> TAIL)", padding=8)
        self.columnconfigure(0, weight=1)

        self._canvas = tk.Canvas(
            self,
            height=96,
            bg="#FAFAFA",
            highlightthickness=1,
            highlightbackground="#D0D7DE",
        )
        self._canvas.grid(row=0, column=0, sticky="ew")

        self._xscroll = ttk.Scrollbar(
            self,
            orient="horizontal",
            command=self._canvas.xview,
        )
        self._xscroll.grid(row=1, column=0, sticky="ew", pady=(4, 0))
        self._canvas.configure(xscrollcommand=self._xscroll.set)

    def render(self, queue: tuple[Subset, ...], step_count: int) -> None:
        self._canvas.delete("all")
        if not queue:
            self._canvas.create_text(
                240,
                48,
                text="Очередь пуста (нажмите «Начать»)",
                fill="#6E7781",
                font=("Segoe UI", 10),
            )
            self._canvas.configure(scrollregion=(0, 0, 480, 96))
            return

        x = 16
        box_y1, box_y2 = 28, 72
        last_index = len(queue) - 1

        for idx, subset in enumerate(queue):
            label = _format_subset(subset)
            width = max(56, len(label) * 9 + 22)

            if not subset:
                fill, outline = "#FFF3E0", "#FB8C00"
            elif step_count > 0 and idx == last_index:
                fill, outline = "#E8F5E9", "#43A047"
            else:
                fill, outline = "#E3F2FD", "#1E88E5"

            self._canvas.create_rectangle(
                x,
                box_y1,
                x + width,
                box_y2,
                fill=fill,
                outline=outline,
                width=2,
            )
            self._canvas.create_text(
                x + width / 2,
                (box_y1 + box_y2) / 2,
                text=label,
                font=("Consolas", 11, "bold"),
                fill="#1F2328",
            )

            if idx == 0:
                self._canvas.create_text(
                    x + width / 2,
                    14,
                    text="HEAD",
                    font=("Segoe UI", 8, "bold"),
                    fill="#D97706",
                )
            if idx == last_index and last_index > 0:
                self._canvas.create_text(
                    x + width / 2,
                    14,
                    text="TAIL",
                    font=("Segoe UI", 8, "bold"),
                    fill="#2E7D32",
                )

            x += width
            if idx < last_index:
                self._canvas.create_line(
                    x + 2,
                    50,
                    x + 18,
                    50,
                    arrow=tk.LAST,
                    fill="#8C959F",
                    width=1.5,
                )
                x += 20

        self._canvas.configure(scrollregion=(0, 0, max(x + 16, 480), 96))
        if step_count > 0:
            self._canvas.xview_moveto(1.0)


class CountableSetWindow(ttk.Frame, BaseWindow):
    """Окно визуализации алгоритма без прямого доступа к Runtime."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)

        self._build_input_section()
        self._build_metrics_section()
        self._build_queue_section()
        self._build_history_section()
        self._build_footer_section()
        self._apply_initial_config(_INITIAL_CONFIG)

    def _build_input_section(self) -> None:
        frame = ttk.LabelFrame(self, text="Параметры запуска", padding=8)
        frame.grid(row=0, column=0, sticky="ew")
        frame.columnconfigure(1, weight=1)
        frame.columnconfigure(3, weight=1)

        ttk.Label(frame, text="Режим:").grid(row=0, column=0, sticky="w")
        self._mode = tk.StringVar(master=self, value=ExecutionMode.STEP_BY_STEP.value)
        self.mode_box = ttk.Combobox(
            frame,
            state="readonly",
            textvariable=self._mode,
            values=tuple(mode.value for mode in ExecutionMode),
            width=18,
        )
        self.mode_box.grid(row=0, column=1, padx=(8, 16), sticky="ew")

        ttk.Label(frame, text="Шагов (для run_n_steps):").grid(
            row=0, column=2, sticky="w"
        )
        self._steps = tk.StringVar(master=self, value=str(DEFAULT_BATCH_STEPS))
        self.steps_entry = ttk.Entry(frame, textvariable=self._steps, width=10)
        self.steps_entry.grid(row=0, column=3, padx=(8, 0), sticky="ew")

    def _build_metrics_section(self) -> None:
        frame = ttk.LabelFrame(self, text="Текущее состояние автомата", padding=8)
        frame.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        for col in range(4):
            frame.columnconfigure(col, weight=1)

        self._step_label = ttk.Label(frame, font=("Segoe UI", 10, "bold"))
        self._n_label = ttk.Label(frame, font=("Segoe UI", 10, "bold"))
        self._extracted_label = ttk.Label(frame, font=("Segoe UI", 10))
        self._current_label = ttk.Label(frame, font=("Segoe UI", 10, "bold"))

        self._step_label.grid(row=0, column=0, sticky="w", padx=4)
        self._n_label.grid(row=0, column=1, sticky="w", padx=4)
        self._extracted_label.grid(row=0, column=2, sticky="w", padx=4)
        self._current_label.grid(row=0, column=3, sticky="w", padx=4)

    def _build_queue_section(self) -> None:
        self._queue_view = _QueueVisualizer(self)
        self._queue_view.grid(row=2, column=0, sticky="ew", pady=(10, 0))

    def _build_history_section(self) -> None:
        frame = ttk.LabelFrame(
            self,
            text="Сгенерированные подмножества (yield)",
            padding=8,
        )
        frame.grid(row=3, column=0, sticky="nsew", pady=(10, 0))
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)

        self._history_list = tk.Listbox(
            frame,
            height=8,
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
        mode = ExecutionMode(self._mode.get())
        if mode is ExecutionMode.STEP_BY_STEP:
            return StartInput(mode=mode, target_steps=0)

        raw = self._steps.get().strip()
        try:
            steps = int(raw)
        except ValueError as exc:
            raise ValueError("Количество шагов должно быть целым числом.") from exc

        if steps < 0 or steps > MAX_BATCH_STEPS:
            raise ValueError(
                f"Количество шагов должно быть от 0 до {MAX_BATCH_STEPS}."
            )
        return StartInput(mode=mode, target_steps=steps)

    def render_data(self, presentation: DataPresentation) -> None:
        n_mark = " (+1)" if presentation.n_incremented else ""
        self._step_label.configure(text=f"Шаг: {presentation.step_count}")
        self._n_label.configure(text=f"n = {presentation.n}{n_mark}")
        self._extracted_label.configure(
            text=f"Извлечено S: {_format_subset(presentation.extracted)}"
        )
        self._current_label.configure(
            text=f"Выдано: {_format_subset(presentation.current)}"
        )

        self._queue_view.render(presentation.queue, presentation.step_count)

        self._history_list.delete(0, tk.END)
        for index, subset in enumerate(presentation.history):
            prefix = "Иниц." if index == 0 else f"Шаг {index}"
            self._history_list.insert(tk.END, f"{prefix}: {_format_subset(subset)}")
        if presentation.history:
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
        self.mode_box.configure(
            state="readonly" if presentation.inputs_enabled else "disabled"
        )
        self.steps_entry.configure(
            state="normal" if presentation.inputs_enabled else "disabled"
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


__all__ = ["CountableSetWindow"]