from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..automatos.controller import parse_input
from ..automatos.view import Presentation, SequentialColoringView
from ..contracts import StartInput


class SequentialColoringWindow(ttk.Frame):

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=18)
        self.graph_var = tk.StringVar(value='0-1,1-2,2-3')
        self.colors_var = tk.StringVar(value='3')
        self.tick_count = tk.StringVar(value='Вычислительные тики: 0')
        self.status = tk.StringVar(value='Ожидание запуска.')
        self._presentation = Presentation()
        self._automatic = False
        self._after_id: str | None = None
        self.on_auto_step = None
        self.runtime = None
        self.view = None
        self.delay = tk.IntVar(value=700)

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        ttk.Label(self, text='Последовательное раскрашивание', font=('Segoe UI', 18, 'bold')).grid(row=0, column=0, sticky='w')
        ttk.Label(self, text='Жадная окраска вершин в минимальный доступный цвет.').grid(row=1, column=0, sticky='w', pady=(2, 12))

        inputs = ttk.LabelFrame(self, text='Исходные данные', padding=10)
        inputs.grid(row=2, column=0, sticky='ew')
        inputs.columnconfigure(1, weight=1)
        ttk.Label(inputs, text='Граф:').grid(row=0, column=0, padx=(0, 5))
        self.graph_entry = tk.Entry(inputs, textvariable=self.graph_var, width=30)
        self.graph_entry.grid(row=0, column=1, sticky='ew', padx=(0, 16))
        ttk.Label(inputs, text='Цвета:').grid(row=0, column=2, padx=(0, 5))
        self.colors_entry = tk.Entry(inputs, textvariable=self.colors_var, width=6)
        self.colors_entry.grid(row=0, column=3, sticky='ew', padx=(0, 5))

        toolbar = ttk.Frame(self)
        toolbar.grid(row=3, column=0, sticky='ew', pady=12)
        self.start_button = ttk.Button(toolbar, text='Начать')
        self.next_button = ttk.Button(toolbar, text='Следующий шаг')
        self.auto_button = ttk.Button(toolbar, text='Автоматически', command=self.start_auto)
        self.pause_button = ttk.Button(toolbar, text='Пауза', command=self.stop_auto)
        self.reset_button = ttk.Button(toolbar, text='Сброс')
        for col, button in enumerate((self.start_button, self.next_button, self.auto_button, self.pause_button, self.reset_button)):
            button.grid(row=0, column=col, padx=(0, 7))
        ttk.Label(toolbar, text='Задержка, мс:').grid(row=1, column=0, sticky='w', pady=(9, 0))
        ttk.Scale(toolbar, from_=200, to=1500, variable=self.delay, orient='horizontal').grid(row=1, column=1, columnspan=3, sticky='ew', pady=(9, 0))
        ttk.Label(toolbar, textvariable=self.delay, width=5).grid(row=1, column=4, sticky='w', pady=(9, 0))

        current = ttk.LabelFrame(self, text='Раскраска вершин', padding=10)
        current.grid(row=4, column=0, sticky='nsew', pady=(8, 0))
        current.columnconfigure(0, weight=1)
        current.rowconfigure(0, weight=1)
        self.tree = ttk.Treeview(current, columns=('vertex', 'color'), show='headings', height=8)
        self.tree.heading('vertex', text='Вершина')
        self.tree.heading('color', text='Цвет')
        self.tree.column('vertex', width=120, anchor='center')
        self.tree.column('color', width=80, anchor='center')
        self.tree.grid(row=0, column=0, sticky='nsew')
        scroll = ttk.Scrollbar(current, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.grid(row=0, column=1, sticky='ns')

        self.status_label = ttk.Label(self, textvariable=self.status, font=('Segoe UI', 11, 'bold'), wraplength=720)
        self.status_label.grid(row=5, column=0, sticky='ew', pady=(9, 15))
        self._set_controls()

    def set_runtime(self, runtime) -> None:
        self.runtime = runtime

    def set_view(self, view) -> None:
        self.view = view

    def read_start_input(self) -> StartInput:
        return parse_input(self.graph_var.get(), self.colors_var.get())

    def _set_controls(self) -> None:
        p = self._presentation
        for widget in (self.graph_entry, self.colors_entry, self.start_button):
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
        elif presentation.phase != 'running':
            self._automatic = False
            self._cancel_timer()
        self._set_controls()
        self.tick_count.set(f'Вычислительные тики: {presentation.tick_count}')
        if presentation.error:
            self.status.set(f'Ошибка: {presentation.error}')
            self.status_label.configure(foreground='#a32323')
        elif presentation.phase == 'completed':
            self.status.set('Раскраска завершена.')
            self.status_label.configure(foreground='#237344')
        else:
            self.status.set('Ожидание запуска.' if presentation.phase == 'idle' else 'Вычисление...')
            self.status_label.configure(foreground='#333333')
        self.tree.delete(*self.tree.get_children())
        for i, color in enumerate(presentation.colors):
            tag = 'colored' if color is not None else 'empty'
            self.tree.insert('', 'end', values=(i, color if color is not None else '—'), tags=(tag,))
        self.tree.tag_configure('colored', background='#e6edf2')
        self.tree.tag_configure('empty', background='#ffffff')
        self._schedule()

    def show_error(self, error) -> None:
        self.stop_auto()
        self.status.set(str(error.message))
        self.status_label.configure(foreground='#a32323')
        if getattr(error.phase, 'value', '') != 'payload_source':
            for widget in (self.start_button, self.next_button, self.auto_button, self.reset_button):
                widget.configure(state='disabled')
            self.status.set(f'{error.message} Перезапустите приложение.')