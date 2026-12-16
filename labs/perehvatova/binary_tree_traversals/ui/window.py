import tkinter as tk
from tkinter import ttk, messagebox
from ..contracts import Frame, StartInput
from ..model import parse_nodes, MODES


class Window(ttk.Frame):
    def set_inputs_enabled(self, enabled):
        self.input.configure(state="normal" if enabled else "disabled")
        self.mode.configure(state="readonly" if enabled else "disabled")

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
        ttk.Label(self, text="Дерево по уровням: для узла i дети 2i+1 и 2i+2 (индексы с 0); '-' — нет узла.", wraplength=850).grid(sticky="w")
        inputs = ttk.Frame(self)
        inputs.grid(row=1, column=0, sticky="ew", pady=6)
        inputs.columnconfigure(0, weight=1)
        self.input = ttk.Entry(inputs)
        self.input.grid(row=0,column=0,sticky="ew",padx=(0,8))
        self.mode = ttk.Combobox(inputs, values=tuple(MODES), state="readonly", width=17)
        self.mode.grid(row=0,column=1)
        bar = ttk.Frame(self)
        bar.grid(row=2, column=0, sticky="ew")
        self.controls(bar)
        self.status = ttk.Label(self,text="Выберите вид обхода",wraplength=850)
        self.status.grid(row=3,column=0,sticky="w",pady=7)
        body = ttk.Frame(self)
        body.grid(row=4,column=0,sticky="nsew")
        body.columnconfigure(0,weight=1)
        body.rowconfigure(0,weight=1)
        self.canvas = tk.Canvas(body,bg="white",highlightthickness=1,highlightbackground="#aaaaaa")
        self.canvas.grid(row=0,column=0,sticky="nsew")
        panel = ttk.LabelFrame(body,text="Стек (вершина сверху)",padding=5)
        panel.grid(row=0,column=1,sticky="ns",padx=(8,0))
        self.stack = tk.Listbox(panel,width=18,height=10)
        self.stack.pack(fill="both",expand=True)
        self.info = ttk.Label(self,text="p = nil    q = nil    Tick: 0")
        self.info.grid(row=5,column=0,sticky="w",pady=7)
        self.result = ttk.Label(self,text="Выход: —",wraplength=850,font=("TkDefaultFont",12))
        self.result.grid(row=6,column=0,sticky="w",pady=6)
        ttk.Label(self,text="Жёлтый — текущая операция; зелёный — выданное значение; синий — узел в стеке.").grid(row=7,column=0,sticky="w")
        self.last_frame = None
        self.canvas.bind("<Configure>",lambda e:self.paint())

    def read_start_input(self):
        mode = self.mode.get()
        if mode not in MODES:
            raise ValueError("Выберите вид обхода")
        return StartInput(parse_nodes(self.input.get()), MODES[mode])

    def render(self, frame: Frame):
        self.last_frame = frame
        self.status.configure(text=frame.message)
        val = lambda i: "nil" if i is None else str(frame.nodes[i])
        self.info.configure(text=f"p = {val(frame.p)}    q = {val(frame.q)}    Tick: {frame.ticks}")
        self.stack.delete(0,tk.END)
        for i in reversed(frame.stack):
            self.stack.insert(tk.END,f"{frame.nodes[i]} [#{i}]")
        self.result.configure(text="Выход: "+(" → ".join(val(i) for i in frame.visited) or "—"))
        self.paint()
        self.enable_after_frame(frame.finished)

    def paint(self):
        c = self.canvas
        c.delete("all")
        f = self.last_frame
        if f is None:
            return
        indices = [i for i,v in enumerate(f.nodes) if v is not None]
        if not indices:
            c.create_text(c.winfo_width()/2,50,text="Пустое дерево",fill="#555555")
            return
        # Координаты по симметричному порядку нужны только для расположения узлов.
        order = []
        def layout(i):
            if i >= len(f.nodes) or f.nodes[i] is None:
                return
            layout(2*i+1)
            order.append(i)
            layout(2*i+2)
        layout(0)
        width,height = max(100,c.winfo_width()),max(100,c.winfo_height())
        depth = max((i+1).bit_length() for i in indices)
        dx,dy = (width-20)/(len(order)+1),(height-20)/(depth+1)
        r = max(9,min(22,dx*.43,dy*.35))
        pos = {i:(10+(j+1)*dx,10+((i+1).bit_length())*dy) for j,i in enumerate(order)}
        for i,(x,y) in pos.items():
            if i:
                px,py=pos[(i-1)//2]
                c.create_line(px,py,x,y,fill="#777777",width=1.5)
        for i,(x,y) in pos.items():
            fill = "#ffffff"
            if i in f.stack: fill = "#d9e9fa"
            if i in f.visited: fill = "#d6ebd8"
            if i == f.active: fill = "#ffedb6"
            c.create_oval(x-r,y-r,x+r,y+r,fill=fill,outline="#555555",width=2 if i==f.p else 1)
            c.create_text(x,y,text=str(f.nodes[i]),font=("TkDefaultFont",max(8,int(r*.65))))
