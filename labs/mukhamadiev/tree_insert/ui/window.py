"""Tkinter-окно визуализатора Tree Insert."""

from __future__ import annotations
import tkinter as tk
from tkinter import messagebox, ttk
from ciao.visualization import BaseWindow, UIErrorInfo
from ..contracts import ControlsPresentation, StartRequest, TreeFrame
from ..tree import (
    EXAMPLE_KEY,
    EXAMPLE_KEYS,
    MAX_NODES,
    MAX_VALUE,
    MIN_VALUE,
    build_tree,
    iter_nodes,
    parse_key,
    parse_keys,
)


_MODE_LABELS = {
    "По шагам": False,
    "Автоматически": True,
}

C_CURRENT = "#f6c177"
C_VISITED = "#a7c7e7"
C_NEW = "#a8d5ba"
C_EMPTY = "#ffffff"
C_INK = "#172033"
C_MUTED = "#596579"
C_EDGE = "#8997aa"

NODE_RADIUS = 22
X_STEP = 76
Y_STEP = 72
START_X = 42
TOP_Y = 58


class TreeWindow(ttk.Frame, BaseWindow):
    """Окно рисует DTO от View и предоставляет кнопки как источники событий."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=16)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        self._keys_var = tk.StringVar(self, value=EXAMPLE_KEYS)
        self._key_var = tk.StringVar(self, value=EXAMPLE_KEY)
        self._mode_var = tk.StringVar(self, value="По шагам")
        self._title_var = tk.StringVar(self, value="Ожидание запуска")
        self._message_var = tk.StringVar(
            self,
            value="Введите исходные ключи и ключ, который нужно добавить.",
        )
        self._stats_var = tk.StringVar(self, value="Сравнений: 0")

        self._build_header()
        self._build_input_panel()
        self._build_tree_panel()
        self._build_explanation_panel()
        self._build_buttons()

        self._show_example()
        self.render_controls(
            ControlsPresentation(
                start_enabled=True,
                step_enabled=False,
                reset_enabled=False,
                inputs_enabled=True,
            )
        )

    def _build_header(self) -> None:
        header = ttk.Frame(self)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ttk.Label(
            header,
            text="Вставка в бинарное дерево поиска",
            font=("Segoe UI", 18, "bold"),
        ).pack(anchor="w")

    def _build_input_panel(self) -> None:
        panel = ttk.LabelFrame(self, text="Параметры запуска", padding=10)
        panel.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        panel.columnconfigure(1, weight=1)

        ttk.Label(panel, text="Исходное дерево:").grid(row=0, column=0, sticky="w")
        self._keys_entry = ttk.Entry(
            panel,
            textvariable=self._keys_var,
            font=("Segoe UI", 10),
            width=34,
        )
        self._keys_entry.grid(row=0, column=1, sticky="ew", padx=(10, 18))

        ttk.Label(panel, text="Новый ключ:").grid(row=0, column=2, sticky="e")
        self._key_entry = ttk.Entry(
            panel,
            textvariable=self._key_var,
            font=("Segoe UI", 10),
            width=10,
        )
        self._key_entry.grid(row=0, column=3, sticky="e", padx=(10, 18))

        ttk.Label(panel, text="Режим:").grid(row=0, column=4, sticky="e")
        self._mode_box = ttk.Combobox(
            panel,
            textvariable=self._mode_var,
            values=tuple(_MODE_LABELS),
            state="readonly",
            width=16,
        )
        self._mode_box.grid(row=0, column=5, sticky="e", padx=(10, 0))

    def _build_tree_panel(self) -> None:
        panel = ttk.LabelFrame(self, text="Дерево", padding=10)
        panel.grid(row=2, column=0, sticky="nsew", pady=(0, 12))
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(0, weight=1)

        self._canvas = tk.Canvas(
            panel,
            height=360,
            background="#f4f6fa",
            highlightthickness=1,
            highlightbackground="#d8dee9",
            xscrollincrement=24,
            yscrollincrement=24,
        )
        self._canvas.grid(row=0, column=0, sticky="nsew")

        x_scroll = ttk.Scrollbar(panel, orient="horizontal", command=self._canvas.xview)
        x_scroll.grid(row=1, column=0, sticky="ew", pady=(5, 0))
        y_scroll = ttk.Scrollbar(panel, orient="vertical", command=self._canvas.yview)
        y_scroll.grid(row=0, column=1, sticky="ns")
        self._canvas.configure(
            xscrollcommand=x_scroll.set,
            yscrollcommand=y_scroll.set,
        )

        legend = ttk.Frame(panel)
        legend.grid(row=2, column=0, sticky="w", pady=(9, 0))
        for swatch, label in (
            (C_CURRENT, "текущий узел"),
            (C_VISITED, "пройденные"),
            (C_NEW, "новый узел"),
        ):
            chip = tk.Label(
                legend,
                width=2,
                background=swatch,
                relief="solid",
                bd=1,
            )
            chip.pack(side="left", padx=(0, 4))
            ttk.Label(legend, text=label).pack(side="left", padx=(0, 16))

    def _build_explanation_panel(self) -> None:
        panel = ttk.LabelFrame(self, text="Шаг", padding=10)
        panel.grid(row=3, column=0, sticky="ew", pady=(0, 12))
        panel.columnconfigure(0, weight=1)

        ttk.Label(
            panel,
            textvariable=self._title_var,
            font=("Segoe UI", 11, "bold"),
        ).grid(row=0, column=0, sticky="w")
        ttk.Label(
            panel,
            textvariable=self._message_var,
            wraplength=850,
        ).grid(row=1, column=0, sticky="w", pady=(4, 8))
        ttk.Label(
            panel,
            textvariable=self._stats_var,
            font=("Consolas", 10),
        ).grid(row=2, column=0, sticky="w")

    def _build_buttons(self) -> None:
        buttons = ttk.Frame(self)
        buttons.grid(row=4, column=0, sticky="ew")

        self.start_button = ttk.Button(buttons, text="Начать вставку")
        self.step_button = ttk.Button(buttons, text="Следующий шаг")
        self.reset_button = ttk.Button(buttons, text="Сбросить")

        self.start_button.pack(side="left", padx=(0, 8))
        self.step_button.pack(side="left", padx=8)
        self.reset_button.pack(side="left", padx=8)

    def _show_example(self) -> None:
        """Показывает исходное примерное дерево до запуска алгоритма."""

        self.show_frame(
            TreeFrame(
                tree=build_tree(parse_keys(EXAMPLE_KEYS)),
                key=parse_key(EXAMPLE_KEY),
                current_path="",
                visited_paths=("",),
                new_path=None,
                comparisons=0,
                message="Пример загружен. Нажмите \"Начать вставку\", чтобы найти место для нового узла.",
                done=False,
            )
        )

    def read_start_request(self) -> StartRequest:
        """Возвращает входной DTO или ValueError с пояснением."""

        keys = parse_keys(self._keys_entry.get())
        key = parse_key(self._key_entry.get())
        return StartRequest(
            tree=build_tree(keys),
            key=key,
            automatic=_MODE_LABELS[self._mode_var.get()],
        )

    def render_controls(self, presentation: ControlsPresentation) -> None:
        self._set_button(self.start_button, presentation.start_enabled)
        self._set_button(self.step_button, presentation.step_enabled)
        self._set_button(self.reset_button, presentation.reset_enabled)

        entry_state = "normal" if presentation.inputs_enabled else "disabled"
        self._keys_entry.configure(state=entry_state)
        self._key_entry.configure(state=entry_state)
        self._mode_box.configure(
            state="readonly" if presentation.inputs_enabled else "disabled"
        )

    def show_frame(self, frame: TreeFrame) -> None:
        """Перерисовывает дерево и поясняет последнее действие алгоритма."""

        canvas = self._canvas
        canvas.delete("all")
        nodes = list(iter_nodes(frame.tree))

        canvas.create_text(
            12,
            10,
            anchor="nw",
            text=f"Вставляемый ключ a = {frame.key}",
            fill=C_MUTED,
            font=("Segoe UI", 9),
        )

        if not nodes:
            canvas.create_text(
                380,
                170,
                text="Пустое дерево",
                fill=C_MUTED,
                font=("Segoe UI", 13, "italic"),
            )
            canvas.configure(scrollregion=(0, 0, 760, 360))
        else:
            positions: dict[str, tuple[float, float]] = {}
            for column, (path, _key, depth) in enumerate(nodes):
                positions[path] = (
                    START_X + column * X_STEP,
                    TOP_Y + depth * Y_STEP,
                )

            # Рёбра рисуются первыми, чтобы узлы оставались поверх линий.
            for path, _key, _depth in nodes:
                if path:
                    parent = positions.get(path[:-1])
                    child = positions[path]
                    if parent is not None:
                        canvas.create_line(
                            parent[0],
                            parent[1],
                            child[0],
                            child[1],
                            fill=C_EDGE,
                            width=2,
                        )

            for path, key, _depth in nodes:
                x, y = positions[path]
                if path == frame.new_path:
                    fill, outline = C_NEW, "#39845a"
                elif path == frame.current_path:
                    fill, outline = C_CURRENT, "#b36b16"
                elif path in frame.visited_paths:
                    fill, outline = C_VISITED, "#477da8"
                else:
                    fill, outline = C_EMPTY, "#d8dee9"

                canvas.create_oval(
                    x - NODE_RADIUS,
                    y - NODE_RADIUS,
                    x + NODE_RADIUS,
                    y + NODE_RADIUS,
                    fill=fill,
                    outline=outline,
                    width=2,
                )
                canvas.create_text(
                    x,
                    y,
                    text=str(key),
                    fill=C_INK,
                    font=("Segoe UI", 12, "bold"),
                )

                markers: list[str] = []
                if path == "":
                    markers.append("T")
                if path == frame.current_path:
                    markers.append("p")
                if markers:
                    canvas.create_text(
                        x,
                        y - NODE_RADIUS - 12,
                        text=" / ".join(markers),
                        fill=C_MUTED,
                        font=("Segoe UI", 8, "bold"),
                    )

            max_x = START_X + max(len(nodes) - 1, 0) * X_STEP + NODE_RADIUS + 42
            max_depth = max(depth for _path, _key, depth in nodes)
            max_y = TOP_Y + max_depth * Y_STEP + NODE_RADIUS + 36
            canvas.configure(
                scrollregion=(0, 0, max(760, max_x), max(360, max_y))
            )

        if frame.error:
            self._title_var.set("Ошибка")
        elif frame.done and frame.new_path is not None:
            self._title_var.set("Вставка завершена")
        elif frame.done:
            self._title_var.set("Поиск завершён")
        elif frame.message.startswith("Сброс выполнен"):
            self._title_var.set("Ожидание запуска")
        else:
            self._title_var.set("Поиск места вставки")

        self._message_var.set(frame.message)
        self._stats_var.set(f"Сравнений: {frame.comparisons}")

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message, parent=self)

    @staticmethod
    def _set_button(button: ttk.Button, enabled: bool) -> None:
        button.configure(state="normal" if enabled else "disabled")


__all__ = ["TreeWindow"]
