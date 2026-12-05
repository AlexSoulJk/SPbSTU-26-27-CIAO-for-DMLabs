from __future__ import annotations

import re
import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from .contracts import (
    MAX_VERTICES,
    CalculationMode,
    ControlsPresentation,
    DataPresentation,
    StartInput,
    StatusPresentation,
)

INITIAL_N = 4
INITIAL_EDGES = ((0, 1), (1, 2), (2, 3))

COLUMNS = (
    ("step", "Шаг", 50),
    ("mask", "mask", 90),
    ("Y", "Y", 130),
    ("k", "k", 40),
    ("flag", "flag", 60),
    ("m", "m", 40),
    ("X", "X", 130),
)

_EDGE_RE = re.compile(r"(\d+)\s*-\s*(\d+)")

@dataclass(frozen=True, slots=True)
class _InitialWindowConfig:

    data: DataPresentation
    controls: ControlsPresentation
    status: StatusPresentation


_INITIAL_WINDOW_CONFIG = _InitialWindowConfig(
    data=DataPresentation(INITIAL_N, INITIAL_EDGES, (), 0, (), 0, 2**INITIAL_N),
    controls=ControlsPresentation(True, True, False, False, False, False),
    status=StatusPresentation("Введите граф и выберите режим"),
)


def _format_edges(edges: tuple[tuple[int, int], ...]) -> str:
    return ", ".join(f"{a}-{b}" for a, b in edges)


def _format_set(items: tuple[int, ...]) -> str:
    return "{" + ", ".join(map(str, items)) + "}"


class _MaxSetDataControl(ttk.Frame):

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        self._graph = ttk.Label(self)
        self._graph.grid(row=0, column=0, pady=(0, 4))
        self._details = ttk.Label(self)
        self._details.grid(row=1, column=0, pady=(0, 4))

        table = ttk.Frame(self)
        table.grid(row=2, column=0, sticky="nsew")
        table.columnconfigure(0, weight=1)
        table.rowconfigure(0, weight=1)
        self._tree = ttk.Treeview(
            table,
            columns=[column[0] for column in COLUMNS],
            show="headings",
            height=14,
        )
        for key, title, width in COLUMNS:
            self._tree.heading(key, text=title)
            self._tree.column(key, width=width, anchor="center")
        scroll = ttk.Scrollbar(table, orient="vertical", command=self._tree.yview)
        self._tree.configure(yscrollcommand=scroll.set)
        self._tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

    def render(self, presentation: DataPresentation) -> None:

        self._graph.configure(
            text=f"n = {presentation.n}; E = [{_format_edges(presentation.edges)}]"
        )
        self._details.configure(
            text=(
                f"Обработано масок: {presentation.processed}/{presentation.total}; "
                f"m: {presentation.m}; X: {_format_set(presentation.x)}"
            )
        )
        self._tree.delete(*self._tree.get_children())
        for row in presentation.rows:
            self._tree.insert("", "end", values=row)
        children = self._tree.get_children()
        if children:
            self._tree.see(children[-1])


class MaxSetWindow(ttk.Frame, BaseWindow):

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self._build_input_section(INITIAL_N, INITIAL_EDGES)
        self._build_presentation_section()
        self._build_action_section()
        self._apply_initial_config(_INITIAL_WINDOW_CONFIG)

    def _build_input_section(
        self,
        n: int,
        edges: tuple[tuple[int, int], ...],
    ) -> None:
        """Создаёт поля, из которых формируется StartInput."""

        input_frame = ttk.Frame(self)
        input_frame.grid(row=0, column=0, sticky="ew")
        input_frame.columnconfigure(1, weight=1)

        ttk.Label(input_frame, text="Вершин n:").grid(row=0, column=0, sticky="w")
        self._n = tk.StringVar(master=self, value=str(n))
        self.n_entry = ttk.Entry(input_frame, textvariable=self._n)
        self.n_entry.grid(row=0, column=1, padx=8, sticky="ew")

        ttk.Label(input_frame, text="Рёбра:").grid(row=1, column=0, sticky="w")
        self._edges = tk.StringVar(master=self, value=_format_edges(edges))
        self.edges_entry = ttk.Entry(input_frame, textvariable=self._edges)
        self.edges_entry.grid(row=1, column=1, padx=8, pady=(6, 0), sticky="ew")

        ttk.Label(input_frame, text="Режим:").grid(row=2, column=0, sticky="w")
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

        self._data_control = _MaxSetDataControl(self)
        self._data_control.grid(row=1, column=0, pady=(16, 0), sticky="nsew")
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
        n = self._read_n()
        edges = self._read_edges(n)
        return StartInput(
            n=n,
            edges=edges,
            mode=CalculationMode(self._mode.get()),
        )

    def _read_n(self) -> int:
        text = self._n.get().strip()
        try:
            n = int(text)
        except ValueError:
            raise ValueError(
                f"n должно быть целым числом, получено: «{text}»"
            ) from None
        if not 0 <= n <= MAX_VERTICES:
            raise ValueError(f"n должно быть от 0 до {MAX_VERTICES}, получено: {n}")
        return n

    def _read_edges(self, n: int) -> tuple[tuple[int, int], ...]:

        text = self._edges.get().strip()
        if not text:
            return ()

        edges: set[tuple[int, int]] = set()
        problems: list[str] = []
        for position, token in enumerate(re.split(r"[,;]", text), start=1):
            token = token.strip()
            if not token:
                problems.append(f"фрагмент {position}: пустой (лишняя запятая)")
                continue
            match = _EDGE_RE.fullmatch(token)
            if match is None:
                problems.append(
                    f"фрагмент {position}: «{token}» не похож на ребро вида a-b"
                )
                continue
            a, b = int(match[1]), int(match[2])
            if a == b:
                problems.append(f"ребро {a}-{b}: петли не допускаются")
            elif a >= n or b >= n:
                problems.append(
                    f"ребро {a}-{b}: вершины должны быть от 0 до {n - 1}"
                    if n > 0
                    else f"ребро {a}-{b}: при n = 0 рёбер быть не может"
                )
            else:
                edges.add((min(a, b), max(a, b)))

        if problems:
            raise ValueError("Некорректный ввод рёбер:\n" + "\n".join(problems))
        return tuple(sorted(edges))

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
        input_state = "normal" if presentation.mode_enabled else "disabled"
        self.n_entry.configure(state=input_state)
        self.edges_entry.configure(state=input_state)
        self.mode_box.configure(
            state="readonly" if presentation.mode_enabled else "disabled"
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


__all__ = ["MaxSetWindow"]
