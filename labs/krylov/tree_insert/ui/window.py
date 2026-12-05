import tkinter as tk
from tkinter import ttk, messagebox

from ciao.visualization import BaseWindow
from .. import tree as model
from ..contracts import Input


class Window(BaseWindow):
    def __init__(self, root):
        self.root = root
        root.title(model.title)
        panel = ttk.Frame(root, padding=12)
        panel.pack(fill='both', expand=True)
        tk.Label(panel, text=model.title, bg='#237551', fg='white', anchor='w',
                 padx=14, pady=9, font=('TkDefaultFont', 15, 'bold')).pack(fill='x')
        sidebar = ttk.Frame(panel, padding=(0, 0, 12, 0))
        sidebar.pack(side='left', anchor='n', pady=8)
        self.inputs = ttk.Frame(sidebar)
        self.inputs.pack(fill='x', pady=8)
        controls = ttk.Frame(sidebar)
        controls.pack(fill='x')
        self.auto = tk.BooleanVar(value=False)
        self.mode = ttk.Checkbutton(controls, text='До конца', variable=self.auto)
        self.mode.pack(side='left')
        self.begin = ttk.Button(controls, text='Загрузить')
        self.begin.pack(side='left', padx=8)
        self.next = ttk.Button(controls, text='Шаг')
        self.next.pack(side='left')
        self.note = ttk.Label(sidebar, wraplength=230)
        self.note.pack(anchor='w', pady=8)
        ttk.Label(sidebar, text='Путь поиска').pack(anchor='w')
        self.history = tk.Listbox(sidebar, width=34, height=13)
        self.history.pack(fill='x')
        self.canvas = tk.Canvas(panel, width=720, height=440, bg='#edf6ed', highlightthickness=0)
        self.canvas.pack(fill='both', expand=True)
        self.configure_inputs()

    def configure_inputs(self):
        self.entries = []
        for label, sample in zip(model.fields, model.example):
            ttk.Label(self.inputs, text=label).pack(anchor='w')
            box = tk.Text(self.inputs, height=1, width=29)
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
        self.history.delete(0, tk.END)
        return Input(task, self.auto.get())

    def show_error(self, error):
        messagebox.showerror(error.title, error.message, parent=self.root)

    def show(self, frame):
        self.count += 1
        self.note.configure(text=f'Шаг {self.count}. {frame.note}')
        self.canvas.delete('all')
        self.history.insert(tk.END, frame.note)
        self.history.see(tk.END)
        self.draw(frame)
        self.next.state(['disabled' if frame.done or self.auto.get() else '!disabled'])
        if frame.done:
            self.lock(False)

    def draw(self, frame):
        nodes = dict(frame.rows)
        positions = {}
        # Порядок обхода L–корень–R задаёт горизонтальную координату.
        def place(path):
            if path in nodes:
                place(path+'L')
                positions[path] = (32 + len(positions)*54, 22 + len(path)*32)
                place(path+'R')
        place('')
        for path, point in positions.items():
            if path:
                self.canvas.create_line(*positions[path[:-1]], *point, fill='#697e8e')
        for path, (x, y) in positions.items():
            color = '#ffdb98' if path in frame.marks else '#e4eff4'
            self.canvas.create_oval(x-19, y-14, x+19, y+14, fill=color, outline='#697e8e')
            self.canvas.create_text(x, y, text=str(nodes[path]))
