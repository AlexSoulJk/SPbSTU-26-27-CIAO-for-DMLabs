import tkinter as tk
from tkinter import ttk, messagebox
from ..contracts import Frame, StartInput
from ..model import parse_matrix


class Window(ttk.Frame):
    def set_inputs_enabled(self, enabled):
        self.input.configure(state="normal" if enabled else "disabled")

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

    def controls(self, parent):
        self.auto = tk.BooleanVar(value=False)
        self.delay = tk.IntVar(value=350)
        self.timer = None
        self.start_button = ttk.Button(parent, text="Начать заново")
        self.start_button.pack(side="left", padx=3)
        self.next_button = ttk.Button(parent, text="Шаг", state="disabled")
        self.next_button.pack(side="left", padx=3)
        ttk.Checkbutton(parent, text="Авто", variable=self.auto,
                        command=self.schedule).pack(side="left", padx=8)
        ttk.Label(parent, text="Задержка (мс)").pack(side="left")
        ttk.Scale(parent, from_=100, to=1200, variable=self.delay,
                  length=130).pack(side="left", padx=4)

    def enable_after_frame(self, finished):
        self.set_inputs_enabled(finished)
        self.start_button.configure(state="normal")
        self.next_button.configure(state="disabled" if finished else "normal")
        self.schedule()

    def __init__(self, master):
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(4, weight=1)
        ttk.Label(self, text="Матрица отношения R (0 и 1), одна строка на вершину").grid(sticky="w")
        self.input = tk.Text(self, height=4, width=38, font=("Courier", 13))
        self.input.grid(row=1, column=0, sticky="ew", pady=5)
        bar = ttk.Frame(self)
        bar.grid(row=2, column=0, sticky="ew", pady=4)
        self.controls(bar)
        self.status = ttk.Label(self, text="Введите матрицу и начните вычисление", wraplength=850)
        self.status.grid(row=3, column=0, sticky="w", pady=6)
        self.canvas = tk.Canvas(self, bg="white", highlightthickness=1, highlightbackground="#aaaaaa")
        self.canvas.grid(row=4, column=0, sticky="nsew")
        self.last_frame = None
        self.canvas.bind("<Configure>", lambda e: self.paint())
        self.info = ttk.Label(self, text="Tick: 0 | Проверки: 0")
        self.info.grid(row=5, column=0, sticky="w", pady=5)
        ttk.Label(self, text="Жёлтый — операнды; синий — проверяемая ячейка; зелёный — новая связь.").grid(row=6, column=0, sticky="w")

    def read_start_input(self):
        return StartInput(parse_matrix(self.input.get("1.0", "end")))

    def render(self, frame: Frame):
        self.last_frame = frame
        self.status.configure(text=frame.message)
        n = len(frame.matrix)
        text = f"Tick: {frame.ticks} / {n**3+2*n*n+2*n+1} | Проверки: {frame.checks} / {n**3}"
        if frame.cell:
            i, j, k = frame.cell
            text += f" | i={i+1}, j={j+1}, k={k+1}"
        self.info.configure(text=text)
        self.paint()
        self.enable_after_frame(frame.finished)

    def paint(self):
        c = self.canvas
        c.delete("all")
        f = self.last_frame
        if f is None:
            return
        n = len(f.matrix)
        size = max(18, min(54, (c.winfo_width()-50)/(n+1), (c.winfo_height()-25)/(n+1)))
        x0 = max(8, (c.winfo_width()-(n+1)*size)/2)
        y0 = 10
        for a in range(n):
            c.create_text(x0+(a+1.5)*size, y0+size/2, text=str(a+1), fill="#555555")
            c.create_text(x0+size/2, y0+(a+1.5)*size, text=str(a+1), fill="#555555")
        for j, row in enumerate(f.matrix):
            for k, value in enumerate(row):
                color = "#ffffff"
                if f.cell:
                    i, r, col = f.cell
                    if (j,k) in ((r,i),(i,col)):
                        color = "#fff1bf"
                    if (j,k) == (r,col):
                        color = "#c4e8cd" if f.changed else "#cfe4fa"
                x, y = x0+(k+1)*size, y0+(j+1)*size
                c.create_rectangle(x,y,x+size,y+size,fill=color,outline="#888888")
                c.create_text(x+size/2,y+size/2,text=str(value),font=("TkDefaultFont", 13 if size>30 else 9))
