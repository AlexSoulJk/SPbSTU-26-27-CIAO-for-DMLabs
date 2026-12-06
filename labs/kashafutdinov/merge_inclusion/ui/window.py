"""Tkinter Window визуализатора «Слияние: включение» без доступа к Runtime."""

from __future__ import annotations

import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import (
    CalculationMode,
    ControlsPresentation,
    DataPresentation,
    PointerMark,
    StartInput,
    StatusPresentation,
    StepAction,
)

DEFAULT_A = (2, 5, 7)
DEFAULT_B = (1, 2, 4, 5, 7, 9)

PRESETS: dict[str, tuple[tuple[int, ...], tuple[int, ...]]] = {
    "Пример из отчёта: A ⊆ B": ((2, 5, 7), (1, 2, 4, 5, 7, 9)),
    "Пример из отчёта: MISS (A ⊄ B)": ((2, 6), (1, 2, 4, 7)),
    "Пустой список A (A ⊆ B)": ((), (1, 3, 5)),
    "A длиннее B (pb = nil)": ((1, 3, 8), (1, 3)),
}

_MODE_LABELS = {
    CalculationMode.STEP_BY_STEP: "Пошаговый",
    CalculationMode.RUN_TO_COMPLETION: "До конца",
}
_LABEL_TO_MODE = {label: mode for mode, label in _MODE_LABELS.items()}

_COLOR_MAP = {
    "green": "#b8f2b8",
    "gray": "#d5d9e0",
    "red": "#f8b4b4",
}


def parse_strictly_increasing(raw: str, name: str) -> tuple[int, ...]:
    """Разбирает строку целых чисел и проверяет строгое возрастание."""

    tokens = raw.replace(",", " ").replace(";", " ").split()
    values: list[int] = []
    for token in tokens:
        try:
            values.append(int(token))
        except ValueError as exc:
            raise ValueError(
                f"Список {name}: некорректное целое число {token!r}"
            ) from exc
    for left, right in zip(values, values[1:]):
        if left >= right:
            raise ValueError(
                f"Список {name} должен быть строго упорядочен по возрастанию "
                f"без повторений (нарушение: {left} >= {right})"
            )
    return tuple(values)


@dataclass(frozen=True, slots=True)
class _InitialConfig:
    data: DataPresentation
    controls: ControlsPresentation
    status: StatusPresentation


_INITIAL_CONFIG = _InitialConfig(
    data=DataPresentation(
        list_a=DEFAULT_A,
        list_b=DEFAULT_B,
        pa=1,
        pb=1,
        act=StepAction.INIT,
        res=-1,
        tick_count=0,
        step_count=0,
        paints=(),
        pointers=(
            PointerMark(row=1, index=1, label="pa"),
            PointerMark(row=2, index=1, label="pb"),
        ),
        caption="Нажмите «Начать», чтобы запустить проверку A ⊆ B",
    ),
    controls=ControlsPresentation(True, True, False, False, False, False),
    status=StatusPresentation("Введите упорядоченные списки A и B и выберите режим"),
)


class _InclusionCanvas(ttk.Frame):
    """Отрисовывает примитивы draw_list, paint, pointer и caption."""

    CELL_W = 54
    CELL_H = 44
    CELL_GAP = 12
    LEFT_X = 76
    ROW1_Y = 82
    ROW2_Y = 190
    CANVAS_H = 312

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

        paint_lookup: dict[tuple[int, int], str] = {}
        for item in presentation.paints:
            fill = _COLOR_MAP.get(item.color, "#ffffff")
            for idx in range(item.start, item.end + 1):
                paint_lookup[(item.row, idx)] = fill

        self._draw_list(
            presentation.list_a, row=1, label="A:", paint_lookup=paint_lookup
        )
        self._draw_list(
            presentation.list_b, row=2, label="B:", paint_lookup=paint_lookup
        )

        for ptr in presentation.pointers:
            self._draw_pointer(ptr)

        self._update_caption(presentation)

        max_cells = max(len(presentation.list_a), len(presentation.list_b)) + 1
        total_w = max(720, self.LEFT_X + max_cells * (self.CELL_W + self.CELL_GAP) + 40)
        c.configure(scrollregion=(0, 0, total_w, self.CANVAS_H))

    def _cell_rect(self, row: int, index_1based: int) -> tuple[int, int, int, int]:
        x1 = self.LEFT_X + (index_1based - 1) * (self.CELL_W + self.CELL_GAP)
        y1 = self.ROW1_Y if row == 1 else self.ROW2_Y
        return x1, y1, x1 + self.CELL_W, y1 + self.CELL_H

    def _draw_list(
        self,
        values: tuple[int, ...],
        *,
        row: int,
        label: str,
        paint_lookup: dict[tuple[int, int], str],
    ) -> None:
        c = self._canvas
        y_center = (self.ROW1_Y if row == 1 else self.ROW2_Y) + self.CELL_H // 2
        c.create_text(
            36,
            y_center,
            text=label,
            font=("Segoe UI", 12, "bold"),
            fill="#1f2937",
        )
        for idx, value in enumerate(values, start=1):
            x1, y1, x2, y2 = self._cell_rect(row, idx)
            fill = paint_lookup.get((row, idx), "#ffffff")
            c.create_rectangle(
                x1, y1, x2, y2, fill=fill, outline="#374151", width=1.6
            )
            c.create_text(
                (x1 + x2) / 2,
                (y1 + y2) / 2,
                text=str(value),
                font=("Segoe UI", 12, "bold"),
                fill="#111827",
            )
            c.create_text(
                (x1 + x2) / 2,
                y2 + 16 if row == 1 else y1 - 16,
                text=str(idx),
                font=("Segoe UI", 8),
                fill="#6b7280",
            )

        # Пунктирная ячейка nil в конце списка
        nil_idx = len(values) + 1
        x1, y1, x2, y2 = self._cell_rect(row, nil_idx)
        c.create_rectangle(
            x1, y1, x2, y2, fill="#f9fafb", outline="#6b7280", width=1.4, dash=(4, 3)
        )
        c.create_text(
            (x1 + x2) / 2,
            (y1 + y2) / 2,
            text="nil",
            font=("Consolas", 11),
            fill="#4b5563",
        )

    def _draw_pointer(self, ptr: PointerMark) -> None:
        c = self._canvas
        x1, y1, x2, y2 = self._cell_rect(ptr.row, ptr.index)
        cx = (x1 + x2) / 2
        if ptr.row == 1:
            c.create_line(
                cx, y1 - 34, cx, y1 - 6, arrow=tk.LAST, width=2, fill="#1d4ed8"
            )
            c.create_text(
                cx,
                y1 - 52,
                text=ptr.label,
                font=("Consolas", 11, "bold"),
                fill="#1d4ed8",
            )
        else:
            c.create_line(
                cx, y2 + 34, cx, y2 + 6, arrow=tk.LAST, width=2, fill="#b45309"
            )
            c.create_text(
                cx,
                y2 + 52,
                text=ptr.label,
                font=("Consolas", 11, "bold"),
                fill="#b45309",
            )

    def _update_caption(self, presentation: DataPresentation) -> None:
        res_text = "—" if presentation.res == -1 else str(presentation.res)
        self._caption_label.configure(text=presentation.caption)
        self._meta_label.configure(
            text=(
                f"act = {presentation.act.value}   |   res = {res_text}   |   "
                f"pa = {presentation.pa}, pb = {presentation.pb}   |   "
                f"шаг = {presentation.step_count}   |   tick = {presentation.tick_count}"
            )
        )


class InclusionWindow(ttk.Frame, BaseWindow):
    """Окно визуализатора «Слияние: включение» без доступа к Runtime."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)

        self._build_input_section()
        self._build_canvas_section()
        self._build_action_section()
        self._apply_initial_config(_INITIAL_CONFIG)

    def _build_input_section(self) -> None:
        frame = ttk.LabelFrame(self, text="Входные упорядоченные множества", padding=8)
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

        ttk.Label(frame, text="Список A:").grid(row=1, column=0, sticky="w")
        self._a_var = tk.StringVar(
            master=self, value=", ".join(map(str, DEFAULT_A))
        )
        self.a_entry = ttk.Entry(frame, textvariable=self._a_var)
        self.a_entry.grid(row=1, column=1, padx=8, pady=(0, 6), sticky="ew")

        ttk.Label(frame, text="Список B:").grid(row=2, column=0, sticky="w")
        self._b_var = tk.StringVar(
            master=self, value=", ".join(map(str, DEFAULT_B))
        )
        self.b_entry = ttk.Entry(frame, textvariable=self._b_var)
        self.b_entry.grid(row=2, column=1, padx=8, pady=(0, 6), sticky="ew")

        ttk.Label(frame, text="Режим:").grid(row=3, column=0, sticky="w")
        self._mode_var = tk.StringVar(
            master=self, value=_MODE_LABELS[CalculationMode.STEP_BY_STEP]
        )
        self.mode_box = ttk.Combobox(
            frame,
            state="readonly",
            textvariable=self._mode_var,
            values=tuple(_MODE_LABELS.values()),
        )
        self.mode_box.grid(row=3, column=1, padx=8, sticky="ew")

    def _build_canvas_section(self) -> None:
        self._canvas = _InclusionCanvas(self)
        self._canvas.grid(row=1, column=0, pady=(10, 6), sticky="ew")

        legend = ttk.Frame(self)
        legend.grid(row=2, column=0, sticky="w", pady=(0, 4))
        for color, text in (
            ("#b8f2b8", "найдено в B"),
            ("#d5d9e0", "просмотрено в B"),
            ("#f8b4b4", "элемент отсутствует в B (MISS)"),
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
        a_vals, b_vals = preset
        self._a_var.set(", ".join(map(str, a_vals)))
        self._b_var.set(", ".join(map(str, b_vals)))

    def _apply_initial_config(self, config: _InitialConfig) -> None:
        self.render_data(config.data)
        self.render_controls(config.controls)
        self.render_status(config.status)

    def read_start_input(self) -> StartInput:
        """Считывает и валидирует списки A, B и режим в момент нажатия «Начать»."""

        list_a = parse_strictly_increasing(self._a_var.get(), "A")
        list_b = parse_strictly_increasing(self._b_var.get(), "B")
        mode = _LABEL_TO_MODE[self._mode_var.get()]
        return StartInput(list_a=list_a, list_b=list_b, mode=mode)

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
        self.a_entry.configure(state=entry_state)
        self.b_entry.configure(state=entry_state)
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


__all__ = ["InclusionWindow", "parse_strictly_increasing"]
