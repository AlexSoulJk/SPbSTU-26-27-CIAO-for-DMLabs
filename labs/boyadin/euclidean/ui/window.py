from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..automatos.controller import parse_input
from ..automatos.view import EuclidView, Presentation
from ..contracts import StartInput


class EuclidWindow(ttk.Frame):

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=18)
        self.a_var = tk.StringVar(value='252')
        self.b_var = tk.StringVar(value='105')
        self.delay = tk.IntVar(value=700)
        self.status = tk.StringVar(value='Ожидание запуска.')
        self.values = tk.StringVar(value='a = —     b = —')
        self.equation = tk.StringVar(value='Последняя операция появится после первого шага.')
        self.counts = tk.StringVar(value='Итерации: 0    |    tick: 0')
        self._presentation = Presentation()
        self._automatic = False
        self._after_id: str | None = None
        self.on_auto_step = None
        self.runtime = None
        self.view = None

        self.columnconfigure(0, weight=1)
        self.rowconfigure(5, weight=1)
        ttk.Label(self, text='Алгоритм Евклида', font=('Segoe UI', 18, 'bold')).grid(row=0, column=0, sticky='w')
        ttk.Label(self, text='Нахождение НОД двух натуральных чисел делением с остатком.').grid(row=1, column=0, sticky='w', pady=(2, 12))

        inputs = ttk.LabelFrame(self, text='Исходные данные', padding=10)
        inputs.grid(row=2, column=0, sticky='ew')
        inputs.columnconfigure(1, weight=1)
        inputs.columnconfigure(3, weight=1)
        ttk.Label(inputs, text='a:').grid(row=0, column=0, padx=(0, 5))
        self.a_entry = tk.Entry(inputs, textvariable=self.a_var, width=15)
        self.a_entry.grid(row=0, column=1, sticky='ew', padx=(0, 16))
        ttk.Label(inputs, text='b:').grid(row=0, column=2, padx=(0, 5))
        self.b_entry = tk.Entry(inputs, textvariable=self.b_var, width=15)
        self.b_entry.grid(row=0, column=3, sticky='ew', padx=(0, 10))
        self.example_button = ttk.Button(inputs, text='Пример', command=self.load_example)
        self.example_button.grid(row=0, column=4)

        toolbar = ttk.Frame(self)
        toolbar.grid(row=3, column=0, sticky='ew', pady=12)
        self.init_button = ttk.Button(toolbar, text='Начать')
        self.next_button = ttk.Button(toolbar, text='Следующий шаг')
        self.auto_button = ttk.Button(toolbar, text='Автоматически', command=self.start_auto)
        self.pause_button = ttk.Button(toolbar, text='Пауза', command=self.stop_auto)
        self.reset_button = ttk.Button(toolbar, text='Сброс')
        for col, button in enumerate((self.init_button, self.next_button, self.auto_button, self.pause_button, self.reset_button)):
            button.grid(row=0, column=col, padx=(0, 7))
        ttk.Label(toolbar, text='Задержка, мс:').grid(row=1, column=0, sticky='w', pady=(9, 0))
        ttk.Scale(toolbar, from_=200, to=1500, variable=self.delay, orient='horizontal').grid(row=1, column=1, columnspan=3, sticky='ew', pady=(9, 0))
        ttk.Label(toolbar, textvariable=self.delay, width=5).grid(row=1, column=4, sticky='w', pady=(9, 0))

        current = ttk.LabelFrame(self, text='Текущее состояние', padding=10)
        current.grid(row=4, column=0, sticky='ew')
        current.columnconfigure(0, weight=1)
        ttk.Label(current, textvariable=self.values, font=('Segoe UI', 14, 'bold')).grid(row=0, column=0, sticky='w')
        self.canvas = tk.Canvas(current, height=92, background='white', highlightthickness=0)
        self.canvas.grid(row=1, column=0, sticky='ew', pady=(7, 5))
        self.canvas.bind('<Configure>', lambda _event: self.draw_bars())
        ttk.Label(current, textvariable=self.equation, wraplength=680, justify='left').grid(row=2, column=0, sticky='w')
        ttk.Label(current, textvariable=self.counts).grid(row=3, column=0, sticky='w', pady=(7, 0))

        history = ttk.LabelFrame(self, text='История итераций (значения до замены)', padding=8)
        history.grid(row=5, column=0, sticky='nsew', pady=(12, 8))
        history.columnconfigure(0, weight=1)
        history.rowconfigure(0, weight=1)
        columns = ('n', 'a', 'b', 'q', 'r')
        self.table = ttk.Treeview(history, columns=columns, show='headings', height=7)
        for key, title, width in zip(columns, ('Шаг', 'a', 'b', 'Частное q', 'Остаток r'), (58, 135, 135, 110, 125)):
            self.table.heading(key, text=title)
            self.table.column(key, width=width, minwidth=45, anchor='center')
        self.table.grid(row=0, column=0, sticky='nsew')
        scroll = ttk.Scrollbar(history, orient='vertical', command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        scroll.grid(row=0, column=1, sticky='ns')
        self.table.tag_configure('last', background='#e6edf2')

        self.status_label = ttk.Label(self, textvariable=self.status, font=('Segoe UI', 11, 'bold'), wraplength=720)
        self.status_label.grid(row=6, column=0, sticky='ew', pady=(9, 15))
        self._set_controls()
        self.render(self._presentation)

    def load_example(self) -> None:
        self.a_var.set('252')
        self.b_var.set('105')
        self.status.set('Контрольный пример: 252 и 105.')
        self.status_label.configure(foreground='#333333')

    def set_runtime(self, runtime) -> None:
        self.runtime = runtime

    def set_view(self, view) -> None:
        self.view = view

    def read_start_input(self) -> StartInput:
        return parse_input(self.a_var.get(), self.b_var.get())

    def _set_controls(self) -> None:
        p = self._presentation
        for widget in (self.a_entry, self.b_entry, self.example_button, self.init_button):
            widget.configure(state='normal' if p.can_start else 'disabled')
        for widget in (self.next_button, self.auto_button):
            widget.configure(state='normal' if p.can_step and not self._automatic else 'disabled')
        self.pause_button.configure(state='normal' if self._automatic else 'disabled')
        self.reset_button.configure(state='normal' if p.can_reset else 'disabled')

    def _cancel_timer(self) -> None:
        if self._after_id is not None:
            try:
                self.after_cancel(self._after_id)
            except (tk.TclError, ValueError):
                pass
            self._after_id = None

    def start_auto(self) -> None:
        if self._presentation.can_step and self.on_auto_step is not None:
            self._automatic = True
            self._set_controls()
            self.status.set('Автоматическое выполнение.')
            self._schedule()

    def stop_auto(self) -> None:
        self._automatic = False
        self._cancel_timer()
        self._set_controls()

    def _schedule(self) -> None:
        if self._automatic and self._presentation.can_step and self._after_id is None:
            self._after_id = self.after(int(self.delay.get()), self._auto_step)

    def _auto_step(self) -> None:
        self._after_id = None
        if self._automatic and self._presentation.can_step and self.on_auto_step is not None:
            self.on_auto_step()

    def render(self, presentation) -> None:
        if not isinstance(presentation, Presentation):
            return
        self._presentation = presentation
        if presentation.busy:
            self._cancel_timer()
        elif presentation.data.phase != 'running':
            self._automatic = False
            self._cancel_timer()
        self._set_controls()
        data = presentation.data
        self.counts.set(f'Итерации: {len(data.history)}    |    tick: {data.tick_count}')
        if data.phase == 'idle':
            self.values.set('a = —     b = —')
        else:
            self.values.set(f'a = {data.a}     b = {data.b}')
        if data.history:
            row = data.history[-1]
            self.equation.set(f'{row.first} = {row.second} * {row.quotient} + {row.remainder}')
        else:
            self.equation.set('Последняя операция появится после первого шага.')
        self.status.set('Ожидание запуска.' if data.phase == 'idle' else 'Вычисление...')
        self.status_label.configure(foreground='#237344' if data.phase == 'completed' and not presentation.busy else '#333333')
        self.table.delete(*self.table.get_children())
        for row in data.history:
            iid = self.table.insert('', 'end', values=(row.number, row.first, row.second, row.quotient, row.remainder),
                                    tags=('last',) if row.number == len(data.history) else ())
        if data.history:
            self.table.see(iid)
        self.draw_bars()
        self._schedule()

    def draw_bars(self) -> None:
        canvas = self.canvas
        canvas.delete('all')
        data = self._presentation.data
        if data.phase == 'idle':
            canvas.create_text(12, 45, text='Здесь отображаются текущие a и b.', anchor='w', fill='#6b7280')
            return
        available = max(80, canvas.winfo_width() - 150)
        scale = max(data.initial_a, data.initial_b, 1)
        for y, name, value, color in ((12, 'a', data.a, '#526f92'), (53, 'b', data.b, '#43856c')):
            canvas.create_text(13, y + 12, text=name, fill='#202020')
            canvas.create_rectangle(30, y, 30 + available, y + 25, fill='#edf0f3', outline='')
            if value:
                canvas.create_rectangle(30, y, 30 + max(1, available * value / scale), y + 25, fill=color, outline='')
            canvas.create_text(40 + available, y + 12, text=str(value), anchor='w', fill='#202020')

    def show_error(self, error) -> None:
        self.stop_auto()
        self.status.set(str(error.message))
        self.status_label.configure(foreground='#a32323')
        if getattr(error.phase, 'value', '') != 'payload_source':
            for widget in (self.init_button, self.next_button, self.auto_button, self.reset_button):
                widget.configure(state='disabled')
            self.status.set(f'{error.message} Перезапустите приложение.')