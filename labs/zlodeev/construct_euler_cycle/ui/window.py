from __future__ import annotations
import math
import tkinter as tk
from collections import Counter
from dataclasses import dataclass
from tkinter import messagebox, ttk
from ciao.visualization import BaseWindow, UIErrorInfo
from ..contracts import (ControlsPresentation, DataPresentation, Edge,
                         StartInput, StatusPresentation, validate_graph)

_R = 18
_INITIAL_EDGES = "1-2 1-5 3-5 2-3 3-4 1-3 4-5 5-6 1-6"
_INITIAL_STATUS = "Введите p, v0 и рёбра; граф должен быть эйлеровым"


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
        self.render_controls(ControlsPresentation(True, True, False, False, False, False))
        self.render_status(StatusPresentation(_INITIAL_STATUS))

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
        self._ticks = ttk.Label(self, anchor="w", text="Вычислительных тактов: 0")
        self._ticks.grid(row=3, column=0, sticky="w")
        self._status = ttk.Label(self)
        self._status.grid(row=4, column=0, pady=4)

    def _build_action_section(self) -> None:
        controls = ttk.Frame(self)
        controls.grid(row=5, column=0, pady=(4, 0))
        self.start_button = ttk.Button(controls, text="Начать")
        self.next_button = ttk.Button(controls, text="Следующий кадр")
        self.reset_button = ttk.Button(controls, text="Сброс")
        self.finish_button = ttk.Button(controls, text="К результату")
        for col, btn in enumerate((self.start_button, self.next_button,
                                   self.reset_button, self.finish_button)):
            btn.grid(row=0, column=col, padx=4)

    def set_graph(self, p: int, edges: tuple[Edge, ...]) -> None:
        self._p, self._edges = p, edges
        self._pos = {}
        cx, cy, radius = 260.0, 200.0, 150.0
        for i in range(1, p + 1):
            angle = -math.pi / 2 + 2 * math.pi * (i - 1) / max(p, 1)
            self._pos[i] = (cx + radius * math.cos(angle), cy + radius * math.sin(angle))
        self._redraw(None, ())

    def reset_view(self) -> None:
        self._p = 0
        self._edges = ()
        self._pos = {}
        self._canvas.delete("all")
        self._cycle.configure(text="Цикл: —")
        self.render_status(StatusPresentation(_INITIAL_STATUS))

    def render_ticks(self, count: int) -> None:
        self._ticks.configure(text=f"Вычислительных тактов: {count}")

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
        if any(len(e) != 2 for e in edges):
            raise ValueError("Ребро задаётся парой вершин через дефис, например 1-2")
        validate_graph(p, v0, edges)
        return StartInput(p=p, v0=v0, edges=edges)

    def render_data(self, presentation: DataPresentation) -> None:
        self._redraw(presentation.highlight, presentation.cycle)

    def _redraw(self, highlight: int | None, cycle: tuple[int, ...]) -> None:
        self._canvas.delete("all")
        for x, y in self._edges:
            if x in self._pos and y in self._pos:
                x0, y0 = self._pos[x]
                x1, y1 = self._pos[y]
                self._canvas.create_line(x0, y0, x1, y1, fill="lightgray")
        pairs = list(zip(cycle, cycle[1:]))
        totals = Counter(frozenset(pr) for pr in pairs)
        occ: dict[frozenset, int] = {}
        for idx, (a, b) in enumerate(pairs, 1):
            if a not in self._pos or b not in self._pos:
                continue
            key = frozenset((a, b))
            k = occ.get(key, 0)
            occ[key] = k + 1
            offset = (k - (totals[key] - 1) / 2) * 10
            x0, y0 = self._pos[a]
            x1, y1 = self._pos[b]
            dx, dy = x1 - x0, y1 - y0
            length = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / length, dx / length
            ox, oy = nx * offset, ny * offset
            t0, t1 = _R / length, 1 - _R / length
            sx, sy = x0 + dx * t0 + ox, y0 + dy * t0 + oy
            ex, ey = x0 + dx * t1 + ox, y0 + dy * t1 + oy
            self._canvas.create_line(sx, sy, ex, ey, fill="#1f6fb2", width=2,
                                     arrow=tk.LAST, arrowshape=(10, 12, 4))
            self._canvas.create_text((sx + ex) / 2 + nx * 12, (sy + ey) / 2 + ny * 12,
                                     text=str(idx), fill="#1f6fb2",
                                     font=("TkDefaultFont", 8, "bold"))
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
        self._set_button(self.reset_button, presentation.show_reset, True)
        self._set_button(self.finish_button, presentation.show_finish, True)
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