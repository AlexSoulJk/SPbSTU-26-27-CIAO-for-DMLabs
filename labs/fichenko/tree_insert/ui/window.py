"""Tkinter Window лабораторной «Вставка в дерево сортировки» без доступа к Runtime.

Window только рисует presentation-DTO, которые присылает View, и предоставляет
кнопки как источники событий. Режим вычисления («Пошагово» / «До конца»)
выбирается переключателем и уходит во View вместе с деревом и ключом в
``StartInput``.

Кадр рисуется действиями из отчёта: ``draw_tree`` (узлы и связи дерева) и
``highlight_node`` (подсветка узла).
"""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import (
    CalculationMode,
    ControlsPresentation,
    DataPresentation,
    StartInput,
    StatusPresentation,
    Tree,
)
from ..tree import (
    EXAMPLE_KEY,
    EXAMPLE_KEYS,
    MAX_NODES,
    MAX_VALUE,
    MIN_VALUE,
    height,
    parse_key,
    parse_tree,
)

RADIUS = 17
X_STEP, Y_STEP = 46, 56
MARGIN = 24
HEADER = 38

C_CURRENT = "#ffe08a"
C_NEW = "#8fd18f"
C_VISITED = "#9a9a9a"

_MODE_LABELS = {
    CalculationMode.STEP_BY_STEP: "Пошагово",
    CalculationMode.RUN_TO_COMPLETION: "До конца",
}

_DEFAULT_TREE = parse_tree(EXAMPLE_KEYS)
_DEFAULT_ROOT = _DEFAULT_TREE[0]
_INITIAL_DATA = DataPresentation(
    _DEFAULT_TREE, parse_key(EXAMPLE_KEY), _DEFAULT_ROOT, None, frozenset({_DEFAULT_ROOT})
)
_INITIAL_CONTROLS = ControlsPresentation(
    init_enabled=True, next_enabled=False, inputs_enabled=True
)
_INITIAL_STATUS = StatusPresentation(
    "Введите дерево и ключ a, выберите режим "
    "и нажмите «Загрузить»"
)


def _layout(tree: Tree) -> dict[int, tuple[int, int]]:
    """Ключ -> (номер столбца в порядке обхода, глубина)."""

    positions: dict[int, tuple[int, int]] = {}
    counter = 0

    def walk(node: Tree, depth: int) -> None:
        nonlocal counter
        if node is None:
            return
        key, left, right = node
        walk(left, depth + 1)
        positions[key] = (counter, depth)
        counter += 1
        walk(right, depth + 1)

    walk(tree, 0)
    return positions


class _TreeView(ttk.LabelFrame):
    """Рисует дерево на чёрном Canvas действиями draw_tree и highlight_node."""

    def __init__(self, master: tk.Misc, title: str) -> None:
        super().__init__(master, text=title)
        self._canvas = tk.Canvas(self, bg="black", highlightthickness=0)
        self._canvas.pack(padx=8, pady=8)
        self._centers: dict[int, tuple[float, float]] = {}

    def draw_tree(self, tree: Tree) -> None:
        """Рисует узлы и связи дерева; структуру дерева не меняет."""

        canvas = self._canvas
        positions = _layout(tree)
        count, levels = len(positions), height(tree)
        canvas.config(
            width=max(2 * MARGIN + max(count - 1, 0) * X_STEP + 2 * RADIUS, 300),
            height=HEADER + max(levels - 1, 0) * Y_STEP + 2 * RADIUS + 2 * MARGIN // 2,
        )
        canvas.delete("all")
        self._centers = {
            key: (MARGIN + RADIUS + column * X_STEP, HEADER + RADIUS + depth * Y_STEP)
            for key, (column, depth) in positions.items()
        }
        if tree is None:
            canvas.create_text(
                MARGIN, HEADER + RADIUS, anchor="w", text="дерево пусто (T = nil)",
                font=("TkDefaultFont", 11), fill="#aaaaaa",
            )
            return

        def edges(node: Tree) -> None:
            if node is None:
                return
            key, left, right = node
            for child in (left, right):
                if child is not None:
                    (x1, y1), (x2, y2) = self._centers[key], self._centers[child[0]]
                    canvas.create_line(x1, y1, x2, y2, fill="#888888", width=2)
                    edges(child)

        edges(tree)
        for key in self._centers:
            self._node(key, "black", "white")

    def highlight_node(self, key: int, color: str, label: str | None = None) -> None:
        """Закрашивает узел цветом; label — подпись-указатель над узлом."""

        if key not in self._centers:
            return
        self._node(key, color, "black")
        if label:
            x, y = self._centers[key]
            self._canvas.create_text(
                x, y - RADIUS - 9, text=label,
                font=("TkDefaultFont", 11, "bold"), fill=C_CURRENT,
            )

    def _node(self, key: int, fill: str, text_color: str) -> None:
        x, y = self._centers[key]
        self._canvas.create_oval(
            x - RADIUS, y - RADIUS, x + RADIUS, y + RADIUS, fill=fill, outline="#777777"
        )
        self._canvas.create_text(
            x, y, text=str(key), font=("TkDefaultFont", 11), fill=text_color
        )

    def draw(self, data: DataPresentation) -> None:
        self.draw_tree(data.tree)
        self._canvas.create_text(
            8, 8, anchor="nw", text=f"a = {data.key}",
            font=("TkDefaultFont", 11, "bold"), fill="white",
        )
        for key in data.visited:
            self.highlight_node(key, C_VISITED)
        if data.p is not None:
            self.highlight_node(data.p, C_CURRENT, "p")
        if data.new_key is not None:
            self.highlight_node(data.new_key, C_NEW)


class TreeWindow(ttk.Frame, BaseWindow):
    """Отображает presentation-DTO и предоставляет чистые источники событий."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)
        self._build_input_section()
        self._status = ttk.Label(self, font=("TkDefaultFont", 11, "bold"))
        self._status.grid(row=1, column=0, sticky="w", pady=(10, 0))
        self._build_presentation_section()
        self._build_action_section()
        self._apply_initial_config()

    def _build_input_section(self) -> None:
        """Поля ввода, из которых формируется StartInput."""

        box = ttk.LabelFrame(self, text="Дерево сортировки T и ключ a")
        box.grid(row=0, column=0, sticky="w")
        fields = ttk.Frame(box)
        fields.pack(side="left", padx=6, pady=6, anchor="n")
        self._keys_entry = self._make_entry(
            fields, 0, "Ключи дерева\n(в порядке вставки):", EXAMPLE_KEYS, 36
        )
        self._key_entry = self._make_entry(fields, 1, "Вставляемый ключ a:", EXAMPLE_KEY, 10)
        side = ttk.Frame(box)
        side.pack(side="left", padx=6, pady=6, anchor="n")
        self._mode = tk.StringVar(value=CalculationMode.STEP_BY_STEP.value)
        self._mode_buttons: list[ttk.Radiobutton] = []
        for mode, label in _MODE_LABELS.items():
            button = ttk.Radiobutton(
                side, text=label, value=mode.value, variable=self._mode
            )
            button.pack(anchor="w")
            self._mode_buttons.append(button)
        self.init_button = ttk.Button(side, text="Загрузить / начать заново")
        self.init_button.pack(anchor="w", pady=6)
        ttk.Label(
            side,
            justify="left",
            text=(
                "Числа через пробел, запятую или «;»; ключи дерева различны,\n"
                f"до {MAX_NODES} узлов, значения {MIN_VALUE}…{MAX_VALUE}. "
                "Пустое поле — пустое дерево."
            ),
        ).pack(anchor="w")

    @staticmethod
    def _make_entry(
        master: tk.Misc, row: int, label: str, text: str, width: int
    ) -> ttk.Entry:
        ttk.Label(master, text=label, justify="left").grid(
            row=row, column=0, padx=(0, 6), pady=3, sticky="w"
        )
        entry = ttk.Entry(master, width=width, font=("Courier", 11))
        entry.insert(0, text)
        entry.grid(row=row, column=1, pady=3, sticky="w")
        return entry

    def _build_presentation_section(self) -> None:
        """Холст с деревом."""

        self._tree_view = _TreeView(self, "Дерево сортировки T")
        self._tree_view.grid(row=2, column=0, sticky="w", pady=4)

    def _build_action_section(self) -> None:
        """Источник внешней команды View-автомата: следующий шаг."""

        controls = ttk.Frame(self)
        controls.grid(row=3, column=0, sticky="w", pady=(10, 0))
        self.next_button = ttk.Button(controls, text="Шаг ▶")
        self.next_button.grid(row=0, column=0)

    def _apply_initial_config(self) -> None:
        """Инициализирует окно через те же каналы, что и команды View."""

        self.render_data(_INITIAL_DATA)
        self.render_controls(_INITIAL_CONTROLS)
        self.render_status(_INITIAL_STATUS)

    def read_start_input(self) -> StartInput:
        """Снимает дерево, ключ и режим из полей ввода в момент UI-события."""

        return StartInput(
            parse_tree(self._keys_entry.get()),
            parse_key(self._key_entry.get()),
            CalculationMode(self._mode.get()),
        )

    def render_data(self, presentation: DataPresentation) -> None:
        self._tree_view.draw(presentation)

    def render_controls(self, presentation: ControlsPresentation) -> None:
        self._set_button(self.init_button, presentation.init_enabled)
        self._set_button(self.next_button, presentation.next_enabled)
        for entry in (self._keys_entry, self._key_entry):
            entry.configure(
                state="normal" if presentation.inputs_enabled else "disabled"
            )
        for button in self._mode_buttons:
            self._set_button(button, presentation.inputs_enabled)

    def render_status(self, presentation: StatusPresentation) -> None:
        self._status.configure(text=presentation.text)

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message, parent=self)

    @staticmethod
    def _set_button(button: ttk.Widget, enabled: bool) -> None:
        button.state(["!disabled"] if enabled else ["disabled"])


__all__ = ["TreeWindow"]
