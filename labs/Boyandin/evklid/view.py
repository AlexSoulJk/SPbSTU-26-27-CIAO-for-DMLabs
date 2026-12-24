from __future__ import annotations
import tkinter as tk
from tkinter import ttk
from dataclasses import dataclass
from ciao import AutomatonContext, ViewAutomaton, Emits, State, action, guard, provided_command, required_command, transition
from controller import Phase, Snapshot, StartInput


@dataclass(frozen=True)
class Presentation:
    data: Snapshot = None
    busy: bool = False

    @property
    def can_step(self):
        return self.data.phase in (Phase.RUNNING, Phase.IDLE) and (not self.busy)

    @property
    def can_start(self):
        return self.data.phase is Phase.IDLE

    @property
    def can_reset(self):
        return self.data.phase in (Phase.RUNNING, Phase.COMPLETED)


@dataclass
class ViewContext(AutomatonContext):
    data: Snapshot = None


class EuclidView(ViewAutomaton[ViewContext]):
    idle = State(initial=True)
    pending = State()
    ready = State()
    completed = State()

    @provided_command(external=True)
    def init_clicked(self, request: StartInput) -> None: ...

    @provided_command(external=True)
    def next_clicked(self) -> None: ...

    @provided_command(external=True)
    def reset_clicked(self) -> None: ...

    @provided_command
    def draw(self, snapshot: Snapshot) -> None: ...

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command
    def request_step(self) -> None: ...

    @required_command
    def reset(self) -> None: ...

    @required_command
    def draw_completed(self) -> None: ...

    @required_command(external=True)
    def render(self, presentation: Presentation) -> None: ...

    @action(emits=(render, start))
    def forward_start(self, ctx: ViewContext, request: StartInput, emits: Emits) -> None:
        emits[self.render](Presentation(ctx.data, busy=True))
        emits[self.start](request)

    @action(emits=(render, request_step))
    def forward_next(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render](Presentation(ctx.data, busy=True))
        emits[self.request_step]()

    @action(emits=(render, reset))
    def forward_reset(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render](Presentation(ctx.data, busy=True))
        emits[self.reset]()

    @guard
    def running(self, ctx: ViewContext, snapshot: Snapshot) -> bool:
        return snapshot.phase is Phase.RUNNING and snapshot.b > 0

    @guard
    def checking_zero(self, ctx: ViewContext, snapshot: Snapshot) -> bool:
        return snapshot.phase is Phase.RUNNING and snapshot.b == 0

    @guard
    def finished(self, ctx: ViewContext, snapshot: Snapshot) -> bool:
        return snapshot.phase is Phase.COMPLETED

    @action(emits=(render, draw_completed))
    def display(self, ctx: ViewContext, snapshot: Snapshot, emits: Emits) -> None:
        ctx.data = snapshot
        emits[self.render](Presentation(snapshot))
        emits[self.draw_completed]()

    @action(emits=(render, draw_completed))
    def display_pending(self, ctx: ViewContext, snapshot: Snapshot, emits: Emits) -> None:
        ctx.data = snapshot
        emits[self.render](Presentation(snapshot, busy=True))
        emits[self.draw_completed]()

    on_start = transition(source=idle, event=init_clicked, actions=(forward_start,), target=pending)
    on_next = transition(source=ready, event=next_clicked, actions=(forward_next,), target=pending)
    on_reset_ready = transition(source=ready, event=reset_clicked, actions=(forward_reset,), target=pending)
    on_reset_completed = transition(source=completed, event=reset_clicked, actions=(forward_reset,), target=pending)
    on_draw_zero = transition(source=pending, event=draw, guard=checking_zero, actions=(display_pending,), target=pending)
    on_draw_running = transition(source=pending, event=draw, guard=running, actions=(display,), target=ready)
    on_draw_finished = transition(source=pending, event=draw, guard=finished, actions=(display,), target=completed)
    on_draw_idle = transition(source=pending, event=draw, otherwise=True, actions=(display,), target=idle)
    ignore_pending_init = transition(source=pending, event=init_clicked, target=pending)
    ignore_pending_next = transition(source=pending, event=next_clicked, target=pending)
    ignore_pending_reset = transition(source=pending, event=reset_clicked, target=pending)
    ignore_idle_next = transition(source=idle, event=next_clicked, target=idle)
    ignore_idle_reset = transition(source=idle, event=reset_clicked, target=idle)
    ignore_ready_init = transition(source=ready, event=init_clicked, target=ready)
    ignore_completed_init = transition(source=completed, event=init_clicked, target=completed)
    ignore_completed_next = transition(source=completed, event=next_clicked, target=completed)


class EuclidWindow(ttk.Frame):

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=18)
        self.a_var = tk.StringVar(value='252')
        self.b_var = tk.StringVar(value='105')
        self.delay = tk.IntVar(value=700)
        self.status = tk.StringVar()
        self.values = tk.StringVar(value='—')
        self.equation = tk.StringVar(value='Последняя операция появится после первого шага.')
        self.counts = tk.StringVar(value='Итерации: 0    |    tick: 0')
        self._presentation = Presentation()
        self._automatic = False
        self._after_id: str | None = None
        self.on_auto_step = lambda: None
        self.columnconfigure(0, weight=1)
        self.rowconfigure(5, weight=1)
        ttk.Label(self, text='Алгоритм Евклида', font=('Segoe UI', 18, 'bold')).grid(row=0, column=0, sticky='w')
        ttk.Label(self, text='Нахождение НОД двух натуральных чисел делением с остатком.').grid(row=1, column=0, sticky='w', pady=(2, 12))
        inputs = ttk.LabelFrame(self, text='Исходные данные', padding=10)
        inputs.grid(row=2, column=0, sticky='ew')
        inputs.columnconfigure(1, weight=1)
        inputs.columnconfigure(3, weight=1)
        ttk.Label(inputs, text='a:').grid(row=0, column=0, padx=(0, 5))
        self.a_entry = ttk.Entry(inputs, textvariable=self.a_var, width=15)
        self.a_entry.grid(row=0, column=1, sticky='ew', padx=(0, 16))
        ttk.Label(inputs, text='b:').grid(row=0, column=2, padx=(0, 5))
        self.b_entry = ttk.Entry(inputs, textvariable=self.b_var, width=15)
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

    def load_example(self):
        self.a_var.set('252')
        self.b_var.set('105')

    def read_start_input(self):
        from controller import StartInput
        return StartInput(int(self.a_var.get()), int(self.b_var.get()))

    def set_error(self, error):
        self.status.set(str(error.message))
        self.status_label.configure(foreground='#a32323')
        for widget in (self.init_button, self.next_button, self.auto_button, self.pause_button, self.reset_button):
            widget.configure(state='disabled')

    def show_error(self, error) -> None:
        message = f'{error.title}: {error.message}'
        self.status.set(message)
        self.status_label.configure(foreground='#a32323')
        for widget in (self.init_button, self.next_button, self.auto_button, self.pause_button, self.reset_button):
            widget.configure(state='disabled')

    def render(self, presentation) -> None:
        self._presentation = presentation
        snapshot = getattr(presentation, 'data', None)
        if snapshot is None:
            return
        self.a_var.set(str(snapshot.a))
        self.b_var.set(str(snapshot.b))
        self.values.set(f'a={snapshot.a}  b={snapshot.b}')
        self.counts.set(f'Итерации: {len(snapshot.history)}    |    tick: {snapshot.tick_count}')
        for item in self.table.get_children():
            self.table.delete(item)
        for row in snapshot.history:
            self.table.insert('', 'end', values=(row.number, row.first, row.second, row.quotient, row.remainder), tags=())
        if snapshot.history:
            last = snapshot.history[-1]
            self.equation.set(f'{last.first} = {last.second} * {last.quotient} + {last.remainder}')
        self.values.set(f'a={snapshot.a}  b={snapshot.b}  НОД=')
        if snapshot.phase == 'completed':
            self.values.set(f'НОД = {snapshot.a}')
        self.update_idletasks()

    def draw_bars(self):
        canvas = self.canvas
        canvas.delete('all')
        x, y, w, h = (10, 10, 200, 40)
        snapshot = getattr(self._presentation, 'data', None)
        if snapshot is None:
            return
        color = '#526f92' if snapshot.a > 0 else '#d7e3eb'
        canvas.create_rectangle(x, y, x + w * (snapshot.a / 252), y + h, fill=color)

    def start_auto(self):
        self._automatic = True
        self.auto_button.configure(state='disabled')
        self.next_button.configure(state='normal')
        self._do_auto()

    def stop_auto(self):
        self._automatic = False
        self.auto_button.configure(state='normal')
        if not self._automatic:
            self.next_button.configure(state='disabled')
        if self._after_id is not None:
            try:
                self.after_cancel(self._after_id)
            except ValueError:
                pass
            self._after_id = None

    def _do_auto(self):
        if self._automatic and self.can_step():
            self.on_auto_step()
            self._after_id = self.after(self.delay.get(), self._do_auto)
        else:
            self.stop_auto()

    def can_step(self):
        presentation = getattr(self, '_presentation', None)
        if presentation is None or presentation.data is None:
            return False
        return presentation.data.phase != 'completed'
