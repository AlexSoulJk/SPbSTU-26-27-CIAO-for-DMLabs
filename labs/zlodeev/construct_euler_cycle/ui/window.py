from __future__ import annotations
import math
import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox, ttk
from ciao.visualization import BaseWindow, UIErrorInfo
from ..contracts import (ControlsPresentation, DataPresentation, Edge,
                         StartInput, StatusPresentation)

_R = 18
_INITIAL_EDGES = "1-2 1-5 3-5 2-3 3-4 1-3 4-5 5-6 1-6"


@dataclass(frozen=True, slots=True)
class _InitialWindowConfig:
    controls: ControlsPresentation
    status: StatusPresentation


_INITIAL_WINDOW_CONFIG = _InitialWindowConfig(
    controls=ControlsPresentation(True, True, False, False, False, False),
    status=StatusPresentation("Введите p, v0 и рёбра; степени вершин должны быть чётными"),
)

def _select_all(widget) -> None:
    if isinstance(widget, tk.Text):
        widget.tag_add("sel", "1.0", "end")
    else:
        widget.select_range(0, "end")
        widget.icursor("end")

def _bind_paste_menu(widget) -> None:
    menu = tk.Menu(widget, tearoff=0)
    menu.add_command(label="Вставить", command=lambda: widget.event_generate("<<Paste>>"))
    menu.add_command(label="Выделить всё", command=lambda: _select_all(widget))
    widget.bind("<Button-3>", lambda event: menu.tk_popup(event.x_root, event.y_root))

class Window(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)
        self._p = 0
        self._edges: tuple[Edge, ...] = ()
        self._pos: dict[int, tuple[float, float]] = {}
        self._build_input_section()
        self._build_presentation_section()
        self._build_action_section()
        self.render_controls(_INITIAL_WINDOW_CONFIG.controls)
        self.render_status(_INITIAL_WINDOW_CONFIG.status)

    def _build_input_section(self) -> None:
        frame = ttk.Frame(self)
        frame.grid(row=0, column=0, sticky="ew")
        frame.columnconfigure(5, weight=1)
        ttk.Label(frame, text="p:").grid(row=0, column=0, sticky="w")
        self._p_var = tk.StringVar(master=self, value="6")
        self._p_entry = ttk.Entry(frame, textvariable=self._p_var, width=4)
        self._p_entry.grid(row=0, column=1, sticky="w", padx=(2, 8))
        ttk.Label(frame, text="v0:").grid(row=0, column=2, sticky="w")
        self._v0_var = tk.StringVar(master=self, value="2")
        self._v0_entry = ttk.Entry(frame, textvariable=self._v0_var, width=4)
        self._v0_entry.grid(row=0, column=3, sticky="w", padx=(2, 8))
        ttk.Label(frame, text="Рёбра:").grid(row=0, column=4, sticky="nw")
        self._edges_text = tk.Text(frame, height=3, wrap="word", font=("Courier", 10))
        self._edges_text.grid(row=0, column=5, sticky="ew", padx=(2, 0))
        self._edges_text.insert("1.0", _INITIAL_EDGES)
        for widget in (self._p_entry, self._v0_entry, self._edges_text):
            _bind_paste_menu(widget)

    def _build_presentation_section(self) -> None:
        self._canvas = tk.Canvas(self, width=520, height=400, bg="white")
        self._canvas.grid(row=1, column=0, pady=(8, 4))
        self._cycle = ttk.Label(self, anchor="w")
        self._cycle.grid(row=2, column=0, sticky="w")
        self._status = ttk.Label(self)
        self._status.grid(row=3, column=0, pady=4)

    def _build_action_section(self) -> None:
        controls = ttk.Frame(self)
        controls.grid(row=4, column=0, pady=(4, 0))
        self.start_button = ttk.Button(controls, text="Начать")
        self.next_button = ttk.Button(controls, text="Следующий кадр")
        self.start_button.grid(row=0, column=0, padx=4)
        self.next_button.grid(row=0, column=1, padx=4)

    def set_graph(self, p: int, edges: tuple[Edge, ...]) -> None:
        self._p, self._edges = p, edges
        self._pos = {}
        cx, cy, radius = 260.0, 200.0, 150.0
        for i in range(1, p + 1):
            angle = -math.pi / 2 + 2 * math.pi * (i - 1) / max(p, 1)
            self._pos[i] = (cx + radius * math.cos(angle), cy + radius * math.sin(angle))
        self._redraw(None, ())

    def read_start_input(self) -> StartInput:
        try:
            p = int(self._p_var.get().strip())
            v0 = int(self._v0_var.get().strip())
            raw = self._edges_text.get("1.0", "end")
            edges = tuple(
                tuple(int(part) for part in tok.split("-"))
                for tok in raw.replace(",", " ").split()
            )
        except ValueError as exc:
            raise ValueError(f"Некорректный ввод: {exc}") from exc
        if any(len(e) != 2 or not (1 <= e[0] <= p and 1 <= e[1] <= p) for e in edges):
            raise ValueError("Ребро вне диапазона вершин 1..p")
        if any(e[0] == e[1] for e in edges):
            raise ValueError("Петли не допускаются")
        deg = [0] * (p + 1)
        for x, y in edges:
            deg[x] += 1
            deg[y] += 1
        if any(d % 2 for d in deg[1:]):
            raise ValueError("Есть вершина нечётной степени: граф не эйлеров")
        return StartInput(p=p, v0=v0, edges=edges)

    def render_data(self, presentation: DataPresentation) -> None:
        self._redraw(presentation.highlight, presentation.cycle)

    def _redraw(self, highlight: int | None, cycle: tuple[int, ...]) -> None:
        self._canvas.delete("all")
        for x, y in self._edges:
            if x in self._pos and y in self._pos:
                x0, y0 = self._pos[x]
                x1, y1 = self._pos[y]
                self._canvas.create_line(x0, y0, x1, y1, fill="gray")
        for key, (x, y) in self._pos.items():
            fill = "orange" if key == highlight else "white"
            self._canvas.create_oval(x - _R, y - _R, x + _R, y + _R,
                                     fill=fill, outline="black", width=2)
            self._canvas.create_text(x, y, text=str(key))
        self._cycle.configure(
            text=("Цикл: " + " ".join(map(str, cycle))) if cycle else "Цикл: —")

    def render_controls(self, presentation: ControlsPresentation) -> None:
        self._set_button(self.start_button, presentation.show_start, presentation.input_enabled)
        self._set_button(self.next_button, presentation.show_next, presentation.next_enabled)
        state = "normal" if presentation.input_enabled else "disabled"
        for child in self.winfo_children():
            if isinstance(child, ttk.Frame):
                for grand in child.winfo_children():
                    if isinstance(grand, (ttk.Entry, tk.Text)):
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