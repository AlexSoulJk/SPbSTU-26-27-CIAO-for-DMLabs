import tkinter as tk
from tkinter import ttk, messagebox
from ..contracts import StartInput, Frame
from ..model import parse_input, expression


class Window(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(5, weight=1)
        title = ttk.Frame(self)
        title.grid(row=0, column=0, sticky="ew")
        ttk.Label(title, text="Число переменных (не менее 1):").pack(side="left")
        self.n = ttk.Entry(title, width=5)
        self.n.pack(side="left", padx=8)
        ttk.Label(title, text="Наборы, где f = 1 (двоичные строки):").pack(side="left")
        self.terms = ttk.Entry(title, width=42)
        self.terms.pack(side="left", fill="x", expand=True, padx=8)

        controls = ttk.Frame(self)
        controls.grid(row=1, column=0, sticky="w", pady=10)
        self.start_button = ttk.Button(controls, text="Начать заново")
        self.start_button.pack(side="left", padx=3)
        self.next_button = ttk.Button(controls, text="Шаг", state="disabled")
        self.next_button.pack(side="left", padx=3)
        self.auto = tk.BooleanVar(value=False)
        self.delay = tk.IntVar(value=350)
        self.timer = None
        ttk.Checkbutton(controls, text="Авто", variable=self.auto,
                        command=self.schedule).pack(side="left", padx=8)
        ttk.Label(controls, text="Задержка, мс").pack(side="left")
        ttk.Scale(controls, from_=100, to=1200, variable=self.delay,
                  length=140).pack(side="left", padx=5)

        self.status = ttk.Label(self, text="Введите наборы и нажмите «Начать заново»",
                                wraplength=950)
        self.status.grid(row=2, column=0, sticky="w")
        self.counts = ttk.Label(self, text="Tick: 0")
        self.counts.grid(row=3, column=0, sticky="w", pady=4)
        self.result = ttk.Label(self, text="Минимальная ДНФ: —", wraplength=950)
        self.result.grid(row=4, column=0, sticky="w", pady=5)

        columns = ("A", "B", "U", "P", "S", "best")
        table = ttk.Frame(self)
        table.grid(row=5, column=0, sticky="nsew")
        table.columnconfigure(0, weight=1)
        table.rowconfigure(0, weight=1)
        self.tree = ttk.Treeview(table, columns=columns, show="headings", height=15)
        for col, label in zip(columns, ("A: текущие", "B: новые", "U: склеены",
                                       "P: простые", "S: покрытие", "best: лучшее")):
            self.tree.heading(col, text=label)
            self.tree.column(col, anchor="center", width=145, stretch=True)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scrollbar.set)
        ttk.Label(self, text="* означает любую цифру. Подсвечены сравниваемые конъюнкции из A.").grid(
            row=6, column=0, sticky="w", pady=5)
        self.tree.tag_configure("pair", background="#fff1bf")

    def read_start_input(self):
        n, terms = parse_input(self.n.get(), self.terms.get())
        return StartInput(n, terms)

    def set_inputs_enabled(self, enabled):
        state = "normal" if enabled else "disabled"
        self.n.configure(state=state)
        self.terms.configure(state=state)

    def busy(self):
        self.set_inputs_enabled(False)
        self.start_button.configure(state="disabled")
        self.next_button.configure(state="disabled")

    def show_error(self, error):
        self.stop_timer()
        self.auto.set(False)
        self.set_inputs_enabled(True)
        self.start_button.configure(state="normal")
        self.next_button.configure(state="disabled")
        messagebox.showerror("Ошибка", getattr(error, "message", str(error)))

    def stop_timer(self):
        if self.timer is not None:
            self.after_cancel(self.timer)
            self.timer = None

    def schedule(self):
        self.stop_timer()
        if self.auto.get() and not self.next_button.instate(["disabled"]):
            self.timer = self.after(int(self.delay.get()), self.auto_step)

    def auto_step(self):
        self.timer = None
        if self.auto.get() and not self.next_button.instate(["disabled"]):
            self.next_button.invoke()

    def render(self, frame: Frame):
        self.status.configure(text=frame.message)
        p = len(frame.primes)
        count = f"Tick: {frame.ticks} | Раунды: {frame.round_count} | Пары: {frame.pair_count}"
        if frame.mask is not None:
            count += f" | Подмножество: {frame.mask + 1} / {1 << p}"
        self.counts.configure(text=count)
        self.result.configure(text=f"Лучшая ДНФ: {expression(frame.best)}"
                              + (f"  (литералов: {frame.best_cost})" if frame.best_cost is not None else ""))
        self.tree.delete(*self.tree.get_children())
        groups = (frame.current, frame.generated, frame.glued, frame.primes,
                  frame.candidate, frame.best)
        for row in range(max(map(len, groups), default=0)):
            values = tuple(group[row] if row < len(group) else "" for group in groups)
            tags = ("pair",) if frame.pair and row in frame.pair else ()
            self.tree.insert("", "end", values=values, tags=tags)
        self.start_button.configure(state="normal")
        self.next_button.configure(state="disabled" if frame.finished else "normal")
        self.set_inputs_enabled(frame.finished)
        self.schedule()
