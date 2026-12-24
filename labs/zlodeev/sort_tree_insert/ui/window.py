from __future__ import annotations
import tkinter as tk
from tkinter import messagebox, ttk
from ciao.visualization import BaseWindow, UIErrorInfo
from ..contracts import (ControlsPresentation, DataPresentation, StartInput,
                         StatusPresentation, TreeSnapshot)

_DX, _DY, _R = 70, 80, 20
_INITIAL_STATUS = "Введите ключи исходного дерева и ключ a"


def _layout(tree: TreeSnapshot) -> dict[int, tuple[int, int]]:
    pos: dict[int, tuple[int, int]] = {}
    counter = [0]

    def walk(node: TreeSnapshot, depth: int) -> None:
        if node is None:
            return
        key, left, right = node
        walk(left, depth + 1)
        pos[key] = (counter[0], depth)
        counter[0] += 1
        walk(right, depth + 1)

    walk(tree, 0)
    return pos


class Window(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)
        self._build_input_section()
        self._build_presentation_section()
        self._build_action_section()
        self.render_controls(ControlsPresentation(True, True, False, False, False, False))
        self.render_status(StatusPresentation(_INITIAL_STATUS))

    def _build_input_section(self) -> None:
        frame = ttk.Frame(self)
        frame.grid(row=0, column=0, sticky="ew")
        frame.columnconfigure(1, weight=1)
        ttk.Label(frame, text="Ключи дерева:").grid(row=0, column=0, sticky="w")
        self._keys = tk.StringVar(master=self, value="5 3 7 2 4")
        ttk.Entry(frame, textvariable=self._keys).grid(row=0, column=1, sticky="ew", padx=(4, 12))
        ttk.Label(frame, text="a:").grid(row=0, column=2, sticky="w")
        self._a = tk.StringVar(master=self, value="6")
        ttk.Entry(frame, textvariable=self._a, width=6).grid(row=0, column=3, sticky="w")

    def _build_presentation_section(self) -> None:
        self._canvas = tk.Canvas(self, width=720, height=360, bg="white")
        self._canvas.grid(row=1, column=0, pady=(8, 4), sticky="ew")
        self._status = ttk.Label(self)
        self._status.grid(row=2, column=0, pady=4)
        self._ticks = ttk.Label(self, anchor="w", text="Вычислительных тактов: 0")
        self._ticks.grid(row=3, column=0, sticky="w")

    def _build_action_section(self) -> None:
        controls = ttk.Frame(self)
        controls.grid(row=4, column=0, pady=(4, 0))
        self.start_button = ttk.Button(controls, text="Начать")
        self.next_button = ttk.Button(controls, text="Следующий кадр")
        self.reset_button = ttk.Button(controls, text="Сброс")
        self.finish_button = ttk.Button(controls, text="К результату")
        for col, btn in enumerate((self.start_button, self.next_button,
                                   self.reset_button, self.finish_button)):
            btn.grid(row=0, column=col, padx=4)

    def read_start_input(self) -> StartInput:
        try:
            keys = tuple(int(part) for part in self._keys.get().split())
            a = int(self._a.get().strip())
        except ValueError as exc:
            raise ValueError(f"Некорректный ввод: {exc}") from exc
        if len(keys) != len(set(keys)):
            raise ValueError("Ключи дерева должны быть различны")
        return StartInput(keys=keys, a=a)

    def reset_view(self) -> None:
        self._canvas.delete("all")
        self.render_status(StatusPresentation(_INITIAL_STATUS))

    def render_ticks(self, count: int) -> None:
        self._ticks.configure(text=f"Вычислительных тактов: {count}")

    def render_data(self, presentation: DataPresentation) -> None:
        self._canvas.delete("all")
        pos = _layout(presentation.tree)
        if not pos:
            return
        width = _DX * (max(x for x, _ in pos.values()) + 2)
        height = _DY * (max(y for _, y in pos.values()) + 1) + 40
        self._canvas.configure(width=width, height=height)

        def xy(key: int) -> tuple[float, float]:
            cx, depth = pos[key]
            return _DX * (cx + 1), _DY * depth + 40

        def edges(node: TreeSnapshot) -> None:
            if node is None:
                return
            key, left, right = node
            for child in (left, right):
                if child is not None:
                    x0, y0 = xy(key)
                    x1, y1 = xy(child[0])
                    self._canvas.create_line(x0, y0, x1, y1, fill="gray")
            edges(left)
            edges(right)

        edges(presentation.tree)
        for key in pos:
            x, y = xy(key)
            fill = "orange" if key == presentation.highlight else "white"
            self._canvas.create_oval(x - _R, y - _R, x + _R, y + _R, fill=fill,
                                     outline="black", width=2)
            self._canvas.create_text(x, y, text=str(key))

    def render_controls(self, presentation: ControlsPresentation) -> None:
        self._set_button(self.start_button, presentation.show_start, presentation.input_enabled)
        self._set_button(self.next_button, presentation.show_next, presentation.next_enabled)
        self._set_button(self.reset_button, presentation.show_reset, True)
        self._set_button(self.finish_button, presentation.show_finish, True)
        state = "normal" if presentation.input_enabled else "disabled"
        for child in self.winfo_children():
            if isinstance(child, ttk.Frame):
                for grand in child.winfo_children():
                    if isinstance(grand, ttk.Entry):
                        grand.configure(state=state)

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


__all__ = ["Window"]