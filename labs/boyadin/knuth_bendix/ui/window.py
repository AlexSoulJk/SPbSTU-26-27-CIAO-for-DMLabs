from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..automatos.controller import parse_input
from ..automatos.view import KnuthBendixView, Presentation
from ..contracts import StartInput


class KnuthBendixWindow(ttk.Frame):

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=18)
        self.s1_var = tk.StringVar(value='cba')
        self.s2_var = tk.StringVar(value='abc')
        self.rules_var = tk.StringVar(value='ab->ba')
        self.delay = tk.IntVar(value=700)
        self.tick_count = tk.StringVar(value='Вычислительные тики: 0')
        self.status = tk.StringVar(value='Ожидание запуска.')
        self.s1_label = tk.StringVar(value='s1: —')
        self.s2_label = tk.StringVar(value='s2: —')
        self.result_var = tk.StringVar(value='Результат сравнения: —')
        self._presentation = Presentation()
        self._automatic = False
        self._after_id: str | None = None
        self.on_auto_step = None
        self.runtime = None
        self.view = None

        self.columnconfigure(0, weight=1)
        self.rowconfigure(5, weight=1)
        ttk.Label(self, text='Алгоритм Кнута-Бендикса', font=('Segoe UI', 18, 'bold')).grid(row=0, column=0, sticky='w')
        ttk.Label(self, text='Приведение двух слов к общему виду переписыванием по правилам.').grid(row=1, column=0, sticky='w', pady=(2, 12))

        inputs = ttk.LabelFrame(self, text='Исходные данные', padding=10)
        inputs.grid(row=2, column=0, sticky='ew')
        inputs.columnconfigure(1, weight=1)
        inputs.columnconfigure(3, weight=1)
        ttk.Label(inputs, text='s1:').grid(row=0, column=0, padx=(0, 5))
        self.s1_entry = tk.Entry(inputs, textvariable=self.s1_var, width=20)
        self.s1_entry.grid(row=0, column=1, sticky='ew', padx=(0, 16))
        ttk.Label(inputs, text='s2:').grid(row=0, column=2, padx=(0, 5))
        self.s2_entry = tk.Entry(inputs, textvariable=self.s2_var, width=20)
        self.s2_entry.grid(row=0, column=3, sticky='ew', padx=(0, 5))
        ttk.Label(inputs, text='Правила:').grid(row=1, column=0, padx=(0, 5), pady=(7, 0))
        self.rules_entry = tk.Entry(inputs, textvariable=self.rules_var, width=40)
        self.rules_entry.grid(row=1, column=1, columnspan=3, sticky='ew', padx=(0, 5), pady=(7, 0))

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
        ttk.Label(current, textvariable=self.s1_label, font=('Segoe UI', 14, 'bold')).grid(row=0, column=0, sticky='w')
        ttk.Label(current, textvariable=self.s2_label, font=('Segoe UI', 14, 'bold')).grid(row=1, column=0, sticky='w')
        ttk.Label(current, textvariable=self.result_var, wraplength=680).grid(row=2, column=0, sticky='w', pady=(7, 0))
        ttk.Label(current, textvariable=self.tick_count).grid(row=3, column=0, sticky='w', pady=(7, 0))

        history = ttk.LabelFrame(self, text='История применения правил', padding=8)
        history.grid(row=5, column=0, sticky='nsew', pady=(12, 8))
        history.columnconfigure(0, weight=1)
        history.rowconfigure(0, weight=1)
        self.tree = ttk.Treeview(history, columns=('rule',), show='headings', height=7)
        self.tree.heading('rule', text='Правило')
        self.tree.column('rule', width=280, minwidth=60, anchor='center')
        self.tree.grid(row=0, column=0, sticky='nsew')
        scroll = ttk.Scrollbar(history, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.grid(row=0, column=1, sticky='ns')

        self.status_label = ttk.Label(self, textvariable=self.status, font=('Segoe UI', 11, 'bold'), wraplength=720)
        self.status_label.grid(row=6, column=0, sticky='ew', pady=(9, 15))
        self._set_controls()

    def set_runtime(self, runtime) -> None:
        self.runtime = runtime

    def set_view(self, view) -> None:
        self.view = view

    def read_start_input(self) -> StartInput:
        return parse_input(self.s1_var.get(), self.s2_var.get(), self.rules_var.get())

    def _set_controls(self) -> None:
        p = self._presentation
        for widget in (self.s1_entry, self.s2_entry, self.rules_entry, self.init_button):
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
        self.s1_label.set(f's1: {presentation.s1}')
        self.s2_label.set(f's2: {presentation.s2}')
        self.tick_count.set(f'Вычислительные тики: {presentation.tick_count}')
        if presentation.result == 'equal':
            self.result_var.set('Результат сравнения: s1 == s2')
        elif presentation.result == 'not_equal':
            self.result_var.set('Результат сравнения: s1 != s2')
        else:
            self.result_var.set('Результат сравнения: в процессе')
        self.status.set('Ожидание запуска.' if presentation.phase == 'idle' else 'Вычисление...')
        self.status_label.configure(foreground='#237344' if presentation.result in ('equal', 'not_equal') else '#333333')
        self.tree.delete(*self.tree.get_children())
        for step in presentation.trace:
            self.tree.insert('', 'end', values=(step,))
        self._schedule()

    def show_error(self, error) -> None:
        self.stop_auto()
        self.status.set(str(error.message))
        self.status_label.configure(foreground='#a32323')
        if getattr(error.phase, 'value', '') != 'payload_source':
            for widget in (self.init_button, self.next_button, self.auto_button, self.reset_button):
                widget.configure(state='disabled')
            self.status.set(f'{error.message} Перезапустите приложение.')