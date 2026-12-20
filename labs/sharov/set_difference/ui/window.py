"""Tkinter-окно визуализатора множеств, не связанное с Runtime."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import (
    ControlsPresentation,
    DataPresentation,
    Mode,
    Phase,
    StartInput,
    StatusPresentation,
)


class Window(ttk.Frame, BaseWindow):
    result_symbol = "∖"

    def comparison_verdict(self, presentation: DataPresentation) -> str:
        if presentation.matched:
            return "найдено в B, элемент исключён"
        if presentation.last_j == len(presentation.b) - 1:
            return "не найдено в B, S(x)"
        return "не совпадают, продолжаем поиск"

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=14)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)

        self._a = tk.StringVar(value="1, 2, 3")
        self._b = tk.StringVar(value="2, 4")
        self._mode = tk.StringVar(value=Mode.STEP_BY_STEP.value)

        inputs = ttk.LabelFrame(self, text="Исходные множества", padding=10)
        inputs.grid(row=0, column=0, sticky="ew")
        inputs.columnconfigure(1, weight=1)

        ttk.Label(inputs, text="A:").grid(
            row=0, column=0, sticky="w", padx=(0, 8), pady=4
        )
        self.a_entry = ttk.Entry(inputs, textvariable=self._a)
        self.a_entry.grid(row=0, column=1, sticky="ew", pady=4)

        ttk.Label(inputs, text="B:").grid(
            row=1, column=0, sticky="w", padx=(0, 8), pady=4
        )
        self.b_entry = ttk.Entry(inputs, textvariable=self._b)
        self.b_entry.grid(row=1, column=1, sticky="ew", pady=4)

        ttk.Label(
            inputs,
            text="Целые числа через запятую, без повторов",
        ).grid(row=2, column=1, sticky="w")

        ttk.Label(inputs, text="Режим:").grid(
            row=3, column=0, sticky="w", padx=(0, 8), pady=(8, 0)
        )
        self.mode_box = ttk.Combobox(
            inputs,
            textvariable=self._mode,
            state="readonly",
            values=(Mode.STEP_BY_STEP.value, Mode.RUN_TO_COMPLETION.value),
            width=24,
        )
        self.mode_box.grid(row=3, column=1, sticky="w", pady=(8, 0))

        metrics = ttk.LabelFrame(self, text="Текущее состояние", padding=10)
        metrics.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        for column in range(4):
            metrics.columnconfigure(column, weight=1)

        self._i = ttk.Label(metrics, font=("Segoe UI", 10, "bold"))
        self._j = ttk.Label(metrics, font=("Segoe UI", 10, "bold"))
        self._cmp = ttk.Label(metrics)
        self._match = ttk.Label(metrics, font=("Segoe UI", 10, "bold"))
        for column, widget in enumerate(
            (self._i, self._j, self._cmp, self._match)
        ):
            widget.grid(row=0, column=column, sticky="w", padx=5)

        visual = ttk.LabelFrame(
            self,
            text="Проверяемая пара и результат",
            padding=10,
        )
        visual.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        self._a_view = ttk.Label(visual, font=("Consolas", 12, "bold"))
        self._b_view = ttk.Label(visual, font=("Consolas", 12, "bold"))
        self._result = ttk.Label(
            visual,
            font=("Segoe UI", 13, "bold"),
            foreground="#176b45",
        )
        self._a_view.grid(row=0, column=0, sticky="w", pady=3)
        self._b_view.grid(row=1, column=0, sticky="w", pady=3)
        self._result.grid(row=2, column=0, sticky="w", pady=(8, 0))

        history = ttk.LabelFrame(self, text="История сравнений", padding=8)
        history.grid(row=3, column=0, sticky="nsew", pady=(10, 0))
        history.columnconfigure(0, weight=1)
        history.rowconfigure(0, weight=1)
        self.log = tk.Listbox(
            history,
            height=8,
            font=("Consolas", 10),
            activestyle="none",
        )
        self.log.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(history, orient="vertical", command=self.log.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.log.configure(yscrollcommand=scroll.set)

        footer = ttk.Frame(self)
        footer.grid(row=4, column=0, sticky="ew", pady=(9, 0))
        footer.columnconfigure(0, weight=1)
        self.status = ttk.Label(footer, anchor="center")
        self.status.grid(row=0, column=0, sticky="ew", pady=(0, 7))

        button_bar = ttk.Frame(footer)
        button_bar.grid(row=1, column=0)
        self.init_button = ttk.Button(button_bar, text="Начать")
        self.next_button = ttk.Button(button_bar, text="Следующий шаг")
        self.reset_button = ttk.Button(button_bar, text="Сброс")
        self.finish_button = ttk.Button(button_bar, text="Завершить")
        buttons = (
            self.init_button,
            self.next_button,
            self.reset_button,
            self.finish_button,
        )
        for column, button in enumerate(buttons):
            button.grid(row=0, column=column, padx=4)

        self.render_data(
            DataPresentation((), (), 0, 0, None, None, (), 0, False, Phase.IDLE)
        )
        self.render_controls(
            ControlsPresentation(True, True, False, False, False, False)
        )
        self.render_status(
            StatusPresentation("Введите множества и нажмите «Начать»")
        )

    @staticmethod
    def _parse(raw: str) -> tuple[int, ...]:
        values: list[int] = []
        parts = raw.replace(";", ",").split(",")

        for part in parts:
            item = part.strip()
            if not item:
                continue
            try:
                values.append(int(item))
            except ValueError:
                raise ValueError(
                    f"Элемент «{item}» не является целым числом."
                ) from None

        if len(values) != len(set(values)):
            raise ValueError("В множестве не должно быть повторяющихся элементов.")

        return tuple(values)

    def read_start_input(self) -> StartInput:
        a = self._parse(self._a.get())
        b = self._parse(self._b.get())
        return StartInput(a, b, Mode(self._mode.get()))

    def render_data(self, presentation: DataPresentation) -> None:
        if presentation.phase is Phase.IDLE or presentation.comparisons == 0:
            self.log.delete(0, tk.END)

        index_a = presentation.last_i
        index_b = presentation.last_j
        text_a = index_a + 1 if index_a is not None else "—"
        text_b = index_b + 1 if index_b is not None else "—"
        self._i.configure(text=f"Индекс A: {text_a}")
        self._j.configure(text=f"Индекс B: {text_b}")
        self._cmp.configure(text=f"Сравнений: {presentation.comparisons}")

        if presentation.matched:
            match_text = "Совпадение"
        elif presentation.comparisons:
            match_text = "Нет совпадения"
        else:
            match_text = "Ожидание"
        self._match.configure(text=match_text)

        def format_set(values: tuple[int, ...], selected: int | None) -> str:
            items = []
            for index, value in enumerate(values):
                is_selected = (
                    index == selected and presentation.phase is Phase.RUNNING
                )
                items.append(f"⟦{value}⟧" if is_selected else str(value))
            return "[" + ", ".join(items) + "]"

        self._a_view.configure(text="A  " + format_set(presentation.a, index_a))
        self._b_view.configure(text="B  " + format_set(presentation.b, index_b))
        result = ", ".join(map(str, presentation.result))
        self._result.configure(
            text=f"A {self.result_symbol} B = {{{result}}}"
        )

        if presentation.comparisons > self.log.size():
            x = presentation.a[index_a] if index_a is not None else "—"
            y = presentation.b[index_b] if index_b is not None else "—"
            verdict = self.comparison_verdict(presentation)
            self.log.insert(
                tk.END,
                f"#{presentation.comparisons}: {x} = {y}  →  {verdict}",
            )
            self.log.see(tk.END)


    def render_controls(self, presentation: ControlsPresentation) -> None:
        controls = (
            (self.init_button, presentation.show_start, True),
            (self.next_button, presentation.show_next, presentation.next_enabled),
            (self.reset_button, presentation.show_reset, True),
            (self.finish_button, presentation.show_finish, True),
        )
        for button, visible, enabled in controls:
            if visible:
                button.grid()
            else:
                button.grid_remove()
            button.state(["!disabled"] if enabled else ["disabled"])

        input_state = "normal" if presentation.inputs_enabled else "disabled"
        self.a_entry.configure(state=input_state)
        self.b_entry.configure(state=input_state)
        mode_state = "readonly" if presentation.inputs_enabled else "disabled"
        self.mode_box.configure(state=mode_state)

    def render_status(self, presentation: StatusPresentation) -> None:
        self.status.configure(text=presentation.text)

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message, parent=self)


