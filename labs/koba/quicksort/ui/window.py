"""Tkinter Window визуализатора «Быстрая сортировка» без доступа к Runtime."""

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

DEFAULT_ARRAY = (8, 15, 24, 18, 9, 49, 20)

PRESETS: dict[str, tuple[int, ...]] = {
    "Пример из лекции: [8, 15, 24, 18, 9, 49, 20]": (8, 15, 24, 18, 9, 49, 20),
    "Обратный порядок (худший случай)": (9, 7, 5, 3, 1),
    "Уже отсортированный массив": (1, 2, 3, 4, 5),
    "Массив с повторениями": (5, 3, 5, 2, 3, 1),
    "Один элемент": (42,),
}

_MODE_LABELS = {
    CalculationMode.STEP_BY_STEP: "Пошаговый",
    CalculationMode.RUN_TO_COMPLETION: "До конца",
}
_LABEL_TO_MODE = {label: mode for mode, label in _MODE_LABELS.items()}

_COLOR_MAP = {
    "white": "#ffffff",
    "green": "#b8f2b8",
    "le": "#bfdbfe",
    "gt": "#fde68a",
    "pivot": "#ddd6fe",
    "gray": "#e5e7eb",
}


def parse_int_array(raw: str) -> tuple[int, ...]:
    """Разбирает строку целых чисел через пробел, запятую или точку с запятой."""

    tokens = raw.replace(",", " ").replace(";", " ").split()
    values: list[int] = []
    for token in tokens:
        try:
            values.append(int(token))
        except ValueError as exc:
            raise ValueError(
                f"Массив A: некорректное целое число {token!r}"
            ) from exc
    return tuple(values)


@dataclass(frozen=True, slots=True)
class _InitialConfig:
    data: DataPresentation
    controls: ControlsPresentation
    status: StatusPresentation


_INITIAL_CONFIG = _InitialConfig(
    data=DataPresentation(
        array=DEFAULT_ARRAY,
        l=1,
        r=len(DEFAULT_ARRAY),
        i=0,
        j=1,
        pivot=None,
        stack=(),
        act=StepAction.INIT,
        tick_count=0,
        step_count=0,
        paints=(),
        pointers=(),
        caption="Нажмите «Начать», чтобы запустить быструю сортировку массива A",
    ),
    controls=ControlsPresentation(True, True, False, False, False, False),
    status=StatusPresentation("Введите числовой массив A и выберите режим"),
)


class _QuicksortCanvas(ttk.Frame):
    """Отрисовывает массив, зоны инварианта Partition, указатели и подпись шага."""

    CELL_W = 56
    CELL_H = 46
    CELL_GAP = 12
    LEFT_X = 76
    ROW_Y = 98
    CANVAS_H = 248

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.columnconfigure(0, weight=1)
        self._canvas = tk.Canvas(
            self,
            width=740,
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
            wraplength=720,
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

        paint_lookup: dict[int, str] = {}
        for item in presentation.paints:
            fill = _COLOR_MAP.get(item.color, "#ffffff")
            for idx in range(item.start, item.end + 1):
                paint_lookup[idx] = fill

        self._draw_array(presentation.array, paint_lookup=paint_lookup)
        self._draw_pointers(presentation.pointers)
        self._update_caption(presentation)

        # +1 слот слева для фиктивной ячейки 0 (начальное i = l - 1)
        total_cells = len(presentation.array) + 1
        total_w = max(
            740,
            self.LEFT_X + total_cells * (self.CELL_W + self.CELL_GAP) + 40,
        )
        c.configure(scrollregion=(0, 0, total_w, self.CANVAS_H))

    def _cell_rect(self, index_0based: int) -> tuple[int, int, int, int]:
        x1 = self.LEFT_X + index_0based * (self.CELL_W + self.CELL_GAP)
        y1 = self.ROW_Y
        return x1, y1, x1 + self.CELL_W, y1 + self.CELL_H

    def _draw_array(
        self,
        values: tuple[int, ...],
        *,
        paint_lookup: dict[int, str],
    ) -> None:
        c = self._canvas
        y_center = self.ROW_Y + self.CELL_H // 2
        c.create_text(
            36,
            y_center,
            text="A:",
            font=("Segoe UI", 12, "bold"),
            fill="#1f2937",
        )

        # Пунктирная ячейка 0 слева для указателя i = l - 1 при l = 1
        x1, y1, x2, y2 = self._cell_rect(0)
        c.create_rectangle(
            x1, y1, x2, y2, fill="#f9fafb", outline="#9ca3af", width=1.2, dash=(4, 3)
        )
        c.create_text(
            (x1 + x2) / 2,
            (y1 + y2) / 2,
            text="·",
            font=("Consolas", 14),
            fill="#9ca3af",
        )
        c.create_text(
            (x1 + x2) / 2,
            y2 + 14,
            text="0",
            font=("Segoe UI", 8),
            fill="#9ca3af",
        )

        for idx, value in enumerate(values, start=1):
            x1, y1, x2, y2 = self._cell_rect(idx)
            fill = paint_lookup.get(idx, "#ffffff")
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
                y2 + 14,
                text=str(idx),
                font=("Segoe UI", 8),
                fill="#6b7280",
            )

    def _draw_pointers(self, pointers: tuple[PointerMark, ...]) -> None:
        grouped: dict[tuple[str, int], list[str]] = {}
        for ptr in pointers:
            grouped.setdefault((ptr.side, ptr.index), []).append(ptr.label)

        c = self._canvas
        for (side, index), labels in grouped.items():
            x1, y1, x2, y2 = self._cell_rect(index)
            cx = (x1 + x2) / 2
            text = ", ".join(labels)
            if side == "top":
                c.create_line(
                    cx, y1 - 38, cx, y1 - 6, arrow=tk.LAST, width=2, fill="#1d4ed8"
                )
                c.create_text(
                    cx,
                    y1 - 54,
                    text=text,
                    font=("Consolas", 11, "bold"),
                    fill="#1d4ed8",
                )
            else:
                c.create_line(
                    cx, y2 + 56, cx, y2 + 26, arrow=tk.LAST, width=2, fill="#b45309"
                )
                c.create_text(
                    cx,
                    y2 + 72,
                    text=text,
                    font=("Consolas", 11, "bold"),
                    fill="#b45309",
                )

    def _update_caption(self, presentation: DataPresentation) -> None:
        pivot_text = "—" if presentation.pivot is None else str(presentation.pivot)
        stack_text = (
            ", ".join(f"[{a}..{b}]" for a, b in reversed(presentation.stack))
            if presentation.stack
            else "пуст"
        )
        self._caption_label.configure(text=presentation.caption)
        self._meta_label.configure(
            text=(
                f"act = {presentation.act.value}   |   x = {pivot_text}   |   "
                f"l = {presentation.l}, r = {presentation.r}, "
                f"i = {presentation.i}, j = {presentation.j}   |   "
                f"стек: {stack_text}   |   шаг = {presentation.step_count}   |   "
                f"tick = {presentation.tick_count}"
            )
        )


class QuicksortWindow(ttk.Frame, BaseWindow):
    """Окно визуализатора «Быстрая сортировка» без доступа к Runtime."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)

        self._build_input_section()
        self._build_canvas_section()
        self._build_action_section()
        self._apply_initial_config(_INITIAL_CONFIG)

    def _build_input_section(self) -> None:
        frame = ttk.LabelFrame(self, text="Входной числовой массив", padding=8)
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
        self._array_var = tk.StringVar(
            master=self, value=", ".join(map(str, DEFAULT_ARRAY))
        )
        self.array_entry = ttk.Entry(frame, textvariable=self._array_var)
        self.array_entry.grid(row=1, column=1, padx=8, pady=(0, 6), sticky="ew")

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
        self._canvas = _QuicksortCanvas(self)
        self._canvas.grid(row=1, column=0, pady=(10, 6), sticky="ew")

        legend = ttk.Frame(self)
        legend.grid(row=2, column=0, sticky="w", pady=(0, 4))
        for color, text in (
            ("#bfdbfe", "≤ x (A[l..i])"),
            ("#fde68a", "> x (A[i+1..j-1])"),
            ("#ddd6fe", "опорный x"),
            ("#b8f2b8", "на своём месте"),
            ("#e5e7eb", "вне [l..r]"),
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
        self._array_var.set(", ".join(map(str, preset)))

    def _apply_initial_config(self, config: _InitialConfig) -> None:
        self.render_data(config.data)
        self.render_controls(config.controls)
        self.render_status(config.status)

    def read_start_input(self) -> StartInput:
        """Считывает и валидирует массив A и режим в момент нажатия «Начать»."""

        array = parse_int_array(self._array_var.get())
        mode = _LABEL_TO_MODE[self._mode_var.get()]
        return StartInput(array=array, mode=mode)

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
        self.array_entry.configure(state=entry_state)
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


__all__ = ["QuicksortWindow", "parse_int_array"]
