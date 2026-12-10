import tkinter as tk
from tkinter import ttk, messagebox

from ciao.visualization import BaseWindow
from .. import parsing as model
from ..contracts import Input


class Window(BaseWindow):
    def __init__(self, root):
        self.root = root
        root.title(model.title)
        panel = ttk.Frame(root, padding=12)
        panel.pack(fill='both', expand=True)
        tk.Label(panel, text=model.title, bg='#634397', fg='white', anchor='w',
                 padx=14, pady=9, font=('TkDefaultFont', 15, 'bold')).pack(fill='x')
        self.inputs = ttk.LabelFrame(panel, text='Исходные данные', padding=6)
        self.inputs.pack(fill='x', pady=8)
        controls = ttk.Frame(panel)
        controls.pack(fill='x')
        self.auto = tk.BooleanVar(value=False)
        self.mode = ttk.Checkbutton(controls, text='До конца', variable=self.auto)
        self.mode.pack(side='left')
        self.begin = ttk.Button(controls, text='Загрузить')
        self.begin.pack(side='left', padx=8)
        self.next = ttk.Button(controls, text='Шаг')
        self.next.pack(side='left')
        self.note = ttk.Label(panel)
        self.note.pack(anchor='w', pady=8)
        ttk.Label(panel, text='Голубой — строка/столбец i · синий — диагональ · жёлтый — проверка · зелёный — новый путь').pack(anchor='w')
        self.canvas = tk.Canvas(panel, width=440, height=418, bg='#f2effa', highlightthickness=0)
        self.canvas.pack(fill='both', expand=True)
        self.configure_inputs()

    def configure_inputs(self):
        self.entries = []
        for label, sample in zip(model.fields, model.example):
            ttk.Label(self.inputs, text='Каждая строка задаёт исходящие рёбра одной вершины.').pack(anchor='w')
            box = tk.Text(self.inputs, height=5, width=50)
            box.insert('1.0', sample)
            box.pack(fill='x')
            self.entries.append(box)
        self.canvas.delete('all')
        self.note.configure(text='Введите данные и нажмите «Загрузить».')
        self.next.state(['disabled'])

    def lock(self, busy):
        for box in self.entries:
            box.configure(state='disabled' if busy else 'normal')
        for widget in (self.mode, self.begin):
            widget.state(['disabled' if busy else '!disabled'])

    def read_input(self):
        task = model.prepare(*(box.get('1.0', 'end-1c') for box in self.entries))
        self.lock(True)
        self.count = 0
        return Input(task, self.auto.get())

    def show_error(self, error):
        messagebox.showerror(error.title, error.message, parent=self.root)

    def show(self, frame):
        self.count += 1
        self.note.configure(text=f'Шаг {self.count}. {frame.note}')
        self.canvas.delete('all')
        self.draw(frame)
        self.next.state(['disabled' if frame.done or self.auto.get() else '!disabled'])
        if frame.done:
            self.lock(False)

    def draw(self, frame):
        pivot = frame.pivot
        for j in range(len(frame.rows)):
            self.canvas.create_text(50 + j*36, 16, text=str(j+1), fill='#7a3e9d' if j == pivot else '#39556c')
        for i, row in enumerate(frame.rows):
            y = 32 + i*36
            label = str(i+1)
            self.canvas.create_text(18, y+14, text=label, fill='#7a3e9d' if i == pivot else '#39556c')
            for j, value in enumerate(row):
                x = 33 + j*36
                if i == j == pivot:
                    color = '#6199d4'
                elif (i, j) in frame.marks:
                    color = '#83d6a4'
                elif (i, j) == frame.active:
                    color = '#ffdb98'
                elif i == pivot or j == pivot:
                    color = '#bcd9f4'
                else:
                    color = '#d6c9ed' if value else '#ffffff'
                self.canvas.create_rectangle(x, y, x+34, y+28, fill=color, outline='#2466a0' if (i, j) == frame.active else 'white',
                                             width=2 if (i, j) == frame.active else 1)
                self.canvas.create_text(x+17, y+14, text=str(value))

