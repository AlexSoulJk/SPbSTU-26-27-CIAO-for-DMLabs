"""Общее окно трёх лабораторных. Runtime доступен только функции подключения."""

import tkinter as tk
from tkinter import messagebox, ttk

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization import BaseWindow, UIErrorInfo
from ciao.visualization.tkinter_connection import TkConnection

INK = "#222222"
OUTLINE = "#666666"
SELECTED = "#dce9f6"
PAPER = "#ffffff"


class Window(ttk.Frame, BaseWindow):
    def __init__(self, root, title, labels, defaults):
        super().__init__(root, padding=12)
        root.title(title)
        root.geometry("790x465")
        root.minsize(645, 450)
        self.pack(fill="both", expand=True)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        form = ttk.Frame(self)
        form.grid(row=1, column=0, sticky="ew", pady=12)
        self.entries = []
        for i, (label, default) in enumerate(zip(labels, defaults)):
            ttk.Label(form, text=label).grid(row=0, column=2 * i, padx=(0, 6))
            entry = ttk.Entry(form, font=("Consolas", 12))
            entry.insert(0, default)
            entry.grid(row=0, column=2 * i + 1, sticky="ew", padx=(0, 12))
            form.columnconfigure(2 * i + 1, weight=1)
            self.entries.append(entry)
        area = ttk.LabelFrame(self, text="Ход алгоритма", padding=4)
        area.grid(row=2, column=0, sticky="nsew")
        self.canvas = tk.Canvas(
            area,
            bg=PAPER,
            highlightthickness=0,
            height=245,
        )
        scroll = ttk.Scrollbar(area, orient="horizontal", command=self.canvas.xview)
        self.canvas.configure(xscrollcommand=scroll.set)
        self.canvas.pack(fill="both", expand=True)
        scroll.pack(fill="x")
        self.ticks = tk.StringVar(value="Вычислительные тики: 0")
        self.status = tk.StringVar()
        ttk.Label(self, textvariable=self.status, wraplength=595).grid(
            sticky="w", pady=(10, 4)
        )
        ttk.Label(self, textvariable=self.ticks).grid(sticky="w")
        bar = ttk.Frame(self)
        bar.grid(sticky="w", pady=(10, 0))
        self.buttons = {}
        for i, (key, label) in enumerate(
            (
                ("start", "По шагам"),
                ("next", "Следующий шаг"),
                ("all", "До конца"),
                ("reset", "Сброс"),
            )
        ):
            button = ttk.Button(bar, text=label)
            button.grid(row=0, column=i, padx=(0, 8))
            self.buttons[key] = button
        self.buttons["continue"] = ttk.Button(bar, text="До конца")
        self.buttons["continue"].grid(row=0, column=2, padx=(0, 8))
        self.idle()

    def idle(self):
        self.controls("idle")
        self.canvas.delete("all")
        self.canvas.configure(scrollregion=(0, 0, 1, 1))
        self.canvas.xview_moveto(0)
        self.label(22, 38, "Введите данные и выберите режим.", 15)
        self.status.set("Готово к запуску")
        self.ticks.set("Вычислительные тики: 0")

    def controls(self, phase: str):
        allowed = {
            "idle": {"start", "all"},
            "step": {"next", "continue", "reset"},
            "busy": set(),
            "done": {"reset"},
        }[phase]
        if phase == "step":
            self.buttons["all"].grid_remove()
            self.buttons["continue"].grid()
        else:
            self.buttons["continue"].grid_remove()
            self.buttons["all"].grid()
        for name, button in self.buttons.items():
            button.state(["!disabled" if name in allowed else "disabled"])
        for entry in self.entries:
            entry.configure(state="normal" if phase == "idle" else "disabled")

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message, parent=self)

    def label(self, x, y, text, size=12, color=INK):
        return self.canvas.create_text(
            x, y, anchor="w", text=text, fill=color, font=("Segoe UI", size)
        )

    def cell(self, x, y, text, width=48, active=False, end=False):
        self.canvas.create_rectangle(
            x,
            y,
            x + width,
            y + 42,
            outline=INK if active else OUTLINE,
            fill=SELECTED if active else PAPER,
            width=2 if active else 1,
            dash=(4, 3) if end else (),
        )
        self.canvas.create_text(
            x + width / 2, y + 21, text=text, font=("Consolas", 15), fill=INK
        )

    def viewport(self, focus=0):
        box = self.canvas.bbox("all")
        width = max(self.canvas.winfo_width(), box[2] + 26)
        self.canvas.configure(scrollregion=(0, 0, width, box[3] + 10))
        self.canvas.xview_moveto(
            max(0, focus - self.canvas.winfo_width() * 0.65) / width
        )


def connect(root, window, build, V, Request):
    program, view = build()
    conn = TkConnection(root, Runtime(program), window, max_steps=100000)

    def bind_start(key, auto):
        def read():
            request = window.read(auto)
            window.controls("busy")
            return request

        conn.bind_event(
            window.buttons[key],
            (view, V.begin),
            payload_source=FactoryPayloadSource(Request, read),
        )

    bind_start("start", False)
    bind_start("all", True)
    conn.bind_event(window.buttons["next"], (view, V.next_clicked))
    conn.bind_event(window.buttons["continue"], (view, V.continue_clicked))
    conn.bind_command((view, V.render), window.render)
    conn.bind_command((view, V.set_controls), window.controls)
    if hasattr(V, "show_number"):
        conn.bind_command((view, V.show_number), window.show_number)
    if hasattr(V, "show_row"):
        conn.bind_command((view, V.show_row), window.show_row)
    return conn


def launch(WindowType, build, V, Request):
    root = tk.Tk()
    window = WindowType(root)
    conn = connect(root, window, build, V, Request)

    def reset():
        nonlocal conn
        commands = {
            key: str(window.buttons[key].cget("command"))
            for key in ("start", "all", "next", "continue")
        }
        conn.dispose()
        for key, command in commands.items():
            button = window.buttons[key]
            button.configure(command="")
            button.deletecommand(command)
        window.idle()
        conn = connect(root, window, build, V, Request)

    window.buttons["reset"].configure(command=reset)
    root.mainloop()


def number(text, minimum):
    text = text.strip()
    if (
        not text.isascii()
        or not text.isdecimal()
        or len(text) > 16
        or int(text) < minimum
    ):
        raise ValueError(f"Введите целое число от {minimum} до 9999999999999999.")
    return int(text)
