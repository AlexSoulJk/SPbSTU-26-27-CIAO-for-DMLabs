"""Tkinter-окно для дерева, стека и последовательности обхода."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import ControlsPresentation, Node, StartInput, StatusPresentation, TraversalMode, TraversalSnapshot


EXAMPLE_TREE = "1, 2, 3, 4, 5, -, 6"
EMPTY_MARKERS = {"-", "nil", "null", "none"}


def parse_tree(text: str) -> Node | None:
    """Читает массив узлов по уровням; «-» обозначает пустого потомка."""

    tokens = [token.strip() for token in text.split(",")]
    if len(tokens) == 1 and not tokens[0]:
        return None
    if len(tokens) > 31:
        raise ValueError("Для визуализации допускается не более 31 позиции")
    values: list[int | None] = []
    for index, token in enumerate(tokens):
        if token.lower() in EMPTY_MARKERS:
            values.append(None)
            continue
        try:
            values.append(int(token))
        except ValueError as error:
            raise ValueError(f"Позиция {index + 1}: ожидается целое число или «-»") from error
    for index, value in enumerate(values):
        if value is not None and index > 0 and values[(index - 1) // 2] is None:
            raise ValueError(f"Позиция {index + 1}: у узла нет родителя")
    nodes: list[Node | None] = [None] * len(values)
    for index in range(len(values) - 1, -1, -1):
        if values[index] is not None:
            left = nodes[2 * index + 1] if 2 * index + 1 < len(nodes) else None
            right = nodes[2 * index + 2] if 2 * index + 2 < len(nodes) else None
            nodes[index] = Node(values[index], left, right)
    return nodes[0]


class TraversalWindow(ttk.Frame, BaseWindow):
    """Отображает типизированные снимки, не обращаясь к Runtime."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)
        self._tree_text = tk.StringVar(self, value=EXAMPLE_TREE)
        self._mode = tk.StringVar(self, value=TraversalMode.INORDER.value)

        ttk.Label(self, text="Дерево по уровням (пустой потомок — «-»):").grid(row=0, column=0, sticky="w")
        ttk.Entry(self, textvariable=self._tree_text, width=75).grid(row=1, column=0, sticky="ew", pady=(2, 8))
        controls = ttk.Frame(self)
        controls.grid(row=2, column=0, sticky="w")
        ttk.Label(controls, text="Обход:").grid(row=0, column=0)
        self.mode_box = ttk.Combobox(controls, textvariable=self._mode, values=tuple(mode.value for mode in TraversalMode), state="readonly", width=24)
        self.mode_box.grid(row=0, column=1, padx=5)
        self.start_button = ttk.Button(controls, text="Начать")
        self.start_button.grid(row=0, column=2, padx=5)
        self.next_button = ttk.Button(controls, text="Следующий шаг", state="disabled")
        self.next_button.grid(row=0, column=3, padx=5)
        self.reset_button = ttk.Button(controls, text="Сброс")
        self.reset_button.grid(row=0, column=4, padx=5)

        self.canvas = tk.Canvas(self, width=900, height=330, background="white")
        self.canvas.grid(row=3, column=0, sticky="ew", pady=10)
        self.stack_label = ttk.Label(self)
        self.stack_label.grid(row=4, column=0, sticky="w")
        self.latest_label = ttk.Label(self)
        self.latest_label.grid(row=5, column=0, sticky="w")
        self.output_label = ttk.Label(self)
        self.output_label.grid(row=6, column=0, sticky="w")
        self.status_label = ttk.Label(self)
        self.status_label.grid(row=7, column=0, sticky="w", pady=(8, 0))
        self.reset()

    def reset(self) -> None:
        self.canvas.delete("all")
        self.stack_label.configure(text="Стек T: []")
        self.latest_label.configure(text="Последнее значение x: —")
        self.output_label.configure(text="Выход: []")
        self.render_status(StatusPresentation("Выберите обход и нажмите «Начать»"))
        self.render_controls(ControlsPresentation(True, False))

    def read_start_input(self) -> StartInput:
        return StartInput(parse_tree(self._tree_text.get()), TraversalMode(self._mode.get()))

    def render_controls(self, controls: ControlsPresentation) -> None:
        self.start_button.configure(state="normal" if controls.start_enabled else "disabled")
        self.next_button.configure(state="normal" if controls.next_enabled else "disabled")
        self.mode_box.configure(state="readonly" if controls.start_enabled else "disabled")

    def render_tree(self, snapshot: TraversalSnapshot) -> None:
        self.canvas.delete("all")
        if snapshot.root is None:
            self.canvas.create_text(450, 160, text="Пустое дерево")
            return

        positions: dict[Node, tuple[float, float]] = {}

        def locate(node: Node, index: int) -> None:
            depth = (index + 1).bit_length() - 1
            first_at_level = (1 << depth) - 1
            slot = index - first_at_level
            x = 900 * (2 * slot + 1) / (2 * (1 << depth))
            y = 40 + depth * 70
            positions[node] = (x, y)
            if node.left is not None:
                locate(node.left, 2 * index + 1)
            if node.right is not None:
                locate(node.right, 2 * index + 2)

        locate(snapshot.root, 0)
        for node, (x, y) in positions.items():
            for child in (node.left, node.right):
                if child is not None:
                    child_x, child_y = positions[child]
                    self.canvas.create_line(x, y + 17, child_x, child_y - 17, fill="#888", width=2)
        for node, (x, y) in positions.items():
            fill = "#f5a623" if node is snapshot.current else "#9ad39a" if node in snapshot.stack else "#79b6eb"
            self.canvas.create_oval(x - 18, y - 18, x + 18, y + 18, fill=fill, outline="#333")
            self.canvas.create_text(x, y, text=str(node.key))

    def render_stack(self, snapshot: TraversalSnapshot) -> None:
        values = [node.key for node in snapshot.stack]
        self.stack_label.configure(text=f"Стек T (вершина справа): {values}")

    def render_output(self, snapshot: TraversalSnapshot) -> None:
        self.latest_label.configure(text=f"Последнее значение x: {snapshot.latest if snapshot.latest is not None else '—'}")
        self.output_label.configure(text=f"Выход: {list(snapshot.output)}")

    def render_status(self, status: StatusPresentation) -> None:
        self.status_label.configure(text=status.text)

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message)
