from __future__ import annotations
import tkinter as tk
from tkinter import messagebox, ttk
from ciao.visualization import BaseWindow, UIErrorInfo
from ..contracts import (ControlsPresentation, DataPresentation, PascalPhase,
                         StartInput, StatusPresentation)

_MAX_W, _MAX_H = 760, 520
_LEFT, _RIGHT, _TOP = 30, 12, 12
_INITIAL_STATUS = "Введите m и n для вычисления C(m, n)"
_LEGEND = ("Оранжевый — текущая ячейка;  зелёный — левый верхний сосед (v);  "
           "синий — правый верхний сосед (u);  золотой — итог;  серый — ещё не вычислено")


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
        ttk.Label(frame, text="m:").grid(row=0, column=0, sticky="w")
        self._m = tk.StringVar(master=self, value="5")
        ttk.Entry(frame, textvariable=self._m, width=6).grid(row=0, column=1, sticky="w", padx=(2, 12))
        ttk.Label(frame, text="n:").grid(row=0, column=2, sticky="w")
        self._n = tk.StringVar(master=self, value="2")
        ttk.Entry(frame, textvariable=self._n, width=6).grid(row=0, column=3, sticky="w")

    def _build_presentation_section(self) -> None:
        self._canvas = tk.Canvas(self, width=520, height=260, bg="white")
        self._canvas.grid(row=1, column=0, pady=(8, 4), sticky="ew")
        self._formula = ttk.Label(self, anchor="w", font=("TkDefaultFont", 11, "bold"))
        self._formula.grid(row=2, column=0, sticky="w")
        self._legend = ttk.Label(self, anchor="w", text=_LEGEND, wraplength=740,
                                 foreground="#555555")
        self._legend.grid(row=3, column=0, sticky="w")
        self._ticks = ttk.Label(self, anchor="w", text="Вычислительных тактов: 0")
        self._ticks.grid(row=4, column=0, sticky="w")
        self._status = ttk.Label(self)
        self._status.grid(row=5, column=0, pady=4)

    def _build_action_section(self) -> None:
        controls = ttk.Frame(self)
        controls.grid(row=6, column=0, pady=(4, 0))
        self.start_button = ttk.Button(controls, text="Начать")
        self.next_button = ttk.Button(controls, text="Следующий кадр")
        self.reset_button = ttk.Button(controls, text="Сброс")
        self.finish_button = ttk.Button(controls, text="К результату")
        for col, btn in enumerate((self.start_button, self.next_button,
                                   self.reset_button, self.finish_button)):
            btn.grid(row=0, column=col, padx=4)

    def read_start_input(self) -> StartInput:
        try:
            m = int(self._m.get().strip())
            n = int(self._n.get().strip())
        except ValueError as exc:
            raise ValueError(f"Некорректный ввод: {exc}") from exc
        if m < 0 or n < 0:
            raise ValueError("m и n должны быть неотрицательными")
        return StartInput(m=m, n=n)

    def reset_view(self) -> None:
        self._canvas.delete("all")
        self._formula.configure(text="")
        self.render_status(StatusPresentation(_INITIAL_STATUS))

    def render_ticks(self, count: int) -> None:
        self._ticks.configure(text=f"Вычислительных тактов: {count}")

    def render_data(self, presentation: DataPresentation) -> None:
        self._canvas.delete("all")
        rows = presentation.rows
        if not rows:
            if presentation.phase is PascalPhase.COMPLETED:
                self._canvas.configure(width=460, height=90)
                self._canvas.create_text(
                    230, 45, font=("TkDefaultFont", 16, "bold"),
                    text=f"C({presentation.m}, {presentation.n}) = {presentation.R}")
                self._formula.configure(
                    text=f"C({presentation.m}, {presentation.n}) = {presentation.R}")
            else:
                self._formula.configure(text="")
            return

        k = presentation.k
        r = len(rows) - 1
        m = r + k
        ch = max(10, min(30, (_MAX_H - 2 * _TOP) // (m + 2),
                         (_MAX_W - _LEFT - _RIGHT) // (m + 2)))
        cw = 2 * ch
        cx = _LEFT + ch * (r + 1)
        y0 = _TOP + ch
        self._canvas.configure(width=_LEFT + (m + 2) * ch + _RIGHT,
                               height=_TOP + (m + 2) * ch + _TOP)
        font = ("TkDefaultFont", max(7, min(11, ch // 3)))
        step_frame = presentation.phase is PascalPhase.RUNNING and presentation.j >= 1
        done = presentation.phase is PascalPhase.COMPLETED

        for t in range(m + 1):
            self._canvas.create_text(6, y0 + t * ch, text=str(t), anchor="w",
                                     fill="gray", font=("TkDefaultFont", 7))

        for i, row in enumerate(rows):
            for j, val in enumerate(row):
                t = i + j
                x = cx + (j - t / 2) * cw
                y = y0 + t * ch
                known = not (step_frame and i == r and j > presentation.j)
                fill = "#f5f5f5"
                outline = "#bbbbbb"
                if known:
                    fill, outline = "white", "black"
                    if done and i == r and j == k:
                        fill = "gold"
                    elif step_frame:
                        if (i, j) == (presentation.i, presentation.j):
                            fill = "#ffb74d"
                        elif (i, j) == (presentation.i, presentation.j - 1):
                            fill = "#c8e6c9"
                        elif (i, j) == (presentation.i - 1, presentation.j):
                            fill = "#bbdefb"
                self._canvas.create_polygon(
                    x, y - ch, x + cw / 2, y, x, y + ch, x - cw / 2, y,
                    fill=fill, outline=outline)
                if known:
                    self._canvas.create_text(x, y, text=str(val), font=font)

        if done:
            self._formula.configure(
                text=f"C({presentation.m}, {presentation.n}) = {presentation.R}")
        elif step_frame:
            i, j = presentation.i, presentation.j
            t = i + j
            self._formula.configure(
                text=f"C({t}, {j}) = C({t - 1}, {j - 1}) + C({t - 1}, {j}) = "
                     f"{presentation.v} + {presentation.u} = "
                     f"{presentation.u + presentation.v}")
        else:
            self._formula.configure(text="Строка 0 массива: C(j, j) = 1 — правая диагональ")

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