import tkinter as tk
from tkinter import ttk, messagebox
from ciao.visualization import BaseWindow
from ..contracts import Frame, Input, Step
from ..parsing import example, prepare


class Window(BaseWindow):
    def __init__(self, root):
        self.root = root
        root.title('Слияние: включение')
        panel = ttk.Frame(root, padding=16)
        panel.pack(fill='both', expand=True)
        ttk.Label(panel, text='Проверка A ⊆ B', font=('TkDefaultFont', 17, 'bold')).pack(anchor='w')
        inputs = ttk.Frame(panel)
        inputs.pack(fill='x', pady=10)
        self.entries = []
        for index, (name, sample) in enumerate(zip(('A', 'B'), example)):
            ttk.Label(inputs, text=name).grid(row=index, column=0, padx=6)
            entry = ttk.Entry(inputs, width=66)
            entry.grid(row=index, column=1, pady=4, sticky='ew')
            entry.insert(0, sample)
            self.entries.append(entry)
        self.automatic = tk.BooleanVar(value=False)
        controls = ttk.Frame(panel)
        controls.pack(fill='x')
        self.mode = ttk.Checkbutton(controls, text='До конца', variable=self.automatic)
        self.mode.pack(side='left')
        self.begin = ttk.Button(controls, text='Загрузить')
        self.begin.pack(side='left', padx=10)
        self.next = ttk.Button(controls, text='Шаг', state='disabled')
        self.next.pack(side='left')
        self.canvas = tk.Canvas(panel, width=720, height=235, bg='#f7f9fb', highlightthickness=0)
        self.canvas.pack(fill='x', pady=12)
        self.status = ttk.Label(panel, text='Введите два возрастающих списка.')
        self.status.pack(anchor='w')
        self.result = ttk.Label(panel, text='', font=('TkDefaultFont', 15, 'bold'))
        self.result.pack(anchor='w', pady=6)
        a, b = prepare(*example)
        self.render(Frame(a, b, 0, 0, Step.END, ''))

    def read_input(self):
        task = prepare(*(entry.get() for entry in self.entries))
        self.lock(True)
        self.result.configure(text='')
        return Input(task, self.automatic.get())

    def lock(self, busy):
        for widget in (*self.entries, self.mode, self.begin):
            widget.state(['disabled' if busy else '!disabled'])

    def show_error(self, error):
        messagebox.showerror(error.title, error.message, parent=self.root)

    def show(self, frame):
        self.render(frame)
        self.status.configure(text=frame.note)
        self.next.state(['disabled' if frame.done or self.automatic.get() else '!disabled'])
        if frame.done:
            self.result.configure(text='A ⊆ B: 1' if frame.result else 'A ⊄ B: 0',
                                  foreground='#19734a' if frame.result else '#a13a35')
            self.lock(False)

    def render(self, frame):
        self.canvas.delete('all')
        for label, values, cursor, y, processed in (
            ('A', frame.a, frame.pa, 57, '#a9dfb6'),
            ('B', frame.b, frame.pb, 133, '#d0d6dc'),
        ):
            self.canvas.create_text(25, y+19, text=label, font=('TkDefaultFont', 13, 'bold'))
            for index, value in enumerate((*values, 'nil')):
                x = 48 + index*58
                fill = processed if index < cursor else '#ffffff'
                if frame.kind is Step.MISS and label == 'A' and index == cursor:
                    fill = '#ffd3cc'
                self.canvas.create_rectangle(x, y, x+52, y+38, fill=fill,
                                             outline='#426778' if index == cursor else '#a8b5bf',
                                             width=2 if index == cursor else 1,
                                             dash=(4, 3) if value == 'nil' else ())
                self.canvas.create_text(x+26, y+19, text=str(value))
            x = 74+cursor*58
            if label == 'A':
                self.canvas.create_text(x, y-34, text='pa')
                self.canvas.create_line(x, y-24, x, y-3, arrow='last', fill='#23566f', width=2)
            else:
                self.canvas.create_text(x, y+72, text='pb')
                self.canvas.create_line(x, y+61, x, y+41, arrow='last', fill='#23566f', width=2)
