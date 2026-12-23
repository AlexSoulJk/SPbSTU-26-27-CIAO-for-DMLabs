from __future__ import annotations
import tkinter as tk
from tkinter import ttk
from dataclasses import dataclass
from ciao import AutomatonContext, ViewAutomaton, Emits, State, action, guard, provided_command, required_command, transition
from controller import Phase, Snapshot, StartInput

@dataclass(frozen=True)
class Presentation:
    edges: tuple = ()
    colors: tuple = ()
    used: int = 0
    phase: str = Phase.IDLE
    busy: bool = False

    @property
    def can_step(self):
        return self.phase in (Phase.RUNNING, Phase.IDLE) and (not self.busy)

    @property
    def can_start(self):
        return self.phase is Phase.IDLE

    @property
    def can_reset(self):
        return self.phase in (Phase.RUNNING, Phase.COMPLETED)

@dataclass
class ViewContext(AutomatonContext):
    edges: tuple = ()
    colors: tuple = ()
    used: int = 0
    phase: str = Phase.IDLE

class SequentialColoringView(ViewAutomaton[ViewContext]):
    idle = State(initial=True)
    pending = State()
    ready = State()
    completed = State()

    @provided_command(external=True)
    def init_clicked(self, request: StartInput) -> None:
        ...

    @provided_command(external=True)
    def next_clicked(self) -> None:
        ...

    @provided_command(external=True)
    def reset_clicked(self) -> None:
        ...

    @provided_command
    def draw(self, snapshot: Snapshot) -> None:
        ...

    @required_command
    def start(self, request: StartInput) -> None:
        ...

    @required_command
    def request_step(self) -> None:
        ...

    @required_command
    def reset(self) -> None:
        ...

    @required_command
    def draw_completed(self) -> None:
        ...

    @required_command(external=True)
    def render(self, presentation: Presentation) -> None:
        ...

    @action(emits=(render, start))
    def forward_start(self, ctx: ViewContext, request: StartInput, emits: Emits) -> None:
        emits[self.render](Presentation(ctx.edges, ctx.colors, ctx.used, ctx.phase, True))
        emits[self.start](request)

    @action(emits=(render, request_step))
    def forward_next(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render](Presentation(ctx.edges, ctx.colors, ctx.used, ctx.phase, True))
        emits[self.request_step]()

    @action(emits=(render, reset))
    def forward_reset(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render](Presentation(ctx.edges, ctx.colors, ctx.used, ctx.phase, True))
        emits[self.reset]()

    @guard
    def running(self, ctx: ViewContext, snapshot: Snapshot) -> bool:
        return snapshot.phase is Phase.RUNNING

    @guard
    def finished(self, ctx: ViewContext, snapshot: Snapshot) -> bool:
        return snapshot.phase is Phase.COMPLETED

    @action(emits=(render, draw_completed))
    def display(self, ctx: ViewContext, snapshot: Snapshot, emits: Emits) -> None:
        ctx.edges = snapshot.edges
        ctx.colors = snapshot.colors
        ctx.used = snapshot.used
        ctx.phase = snapshot.phase
        emits[self.render](Presentation(snapshot.edges, snapshot.colors, snapshot.used, snapshot.phase))
        emits[self.draw_completed]()
    on_start = transition(source=idle, event=init_clicked, actions=(forward_start,), target=pending)
    on_next = transition(source=ready, event=next_clicked, actions=(forward_next,), target=pending)
    on_reset_ready = transition(source=ready, event=reset_clicked, actions=(forward_reset,), target=pending)
    on_reset_completed = transition(source=completed, event=reset_clicked, actions=(forward_reset,), target=pending)
    on_draw_running = transition(source=pending, event=draw, guard=running, actions=(display,), target=ready)
    on_draw_finished = transition(source=pending, event=draw, guard=finished, actions=(display,), target=completed)
    on_draw_idle = transition(source=pending, event=draw, otherwise=True, actions=(display,), target=idle)
    on_start_repeat = transition(source=pending, event=init_clicked, target=pending)
    on_next_repeat = transition(source=pending, event=next_clicked, target=pending)
    on_reset_repeat = transition(source=pending, event=reset_clicked, target=pending)

class SequentialColoringWindow:

    def __init__(self, root: tk.Tk):
        self.root = root
        self.stop_loop = False
        frame = tk.LabelFrame(root, text='Вершины и рёбра')
        frame.grid(row=0, column=0, sticky='nsew', padx=5, pady=5)
        self.tree = ttk.Treeview(frame, columns=('vertex', 'color'), show='headings')
        self.tree.heading('vertex', text='Вершина')
        self.tree.heading('color', text='Цвет')
        self.tree.column('vertex', width=100)
        self.tree.column('color', width=60)
        input_frame = tk.Frame(frame)
        input_frame.grid(row=1, column=0, sticky='ew', pady=(9, 6))
        ttk.Label(input_frame, text='Граф:').grid(row=0, column=0, sticky='e', padx=(0, 5))
        self.graph_var = tk.StringVar(value='0-1,1-2,2-3')
        self.graph_entry = tk.Entry(input_frame, textvariable=self.graph_var, width=30)
        self.graph_entry.grid(row=0, column=1, sticky='ew', padx=(0, 9))
        ttk.Label(input_frame, text='Цвета:').grid(row=0, column=2, sticky='e', padx=(0, 5))
        self.colors_var = tk.StringVar(value='3')
        self.colors_entry = tk.Entry(input_frame, textvariable=self.colors_var, width=6)
        self.colors_entry.grid(row=0, column=3, sticky='ew', padx=(0, 5))
        style = ttk.Style()
        style.configure('Color.TTreeview')
        btn_frame = tk.Frame(root)
        btn_frame.grid(row=1, column=0, pady=5)
        self.start_button = tk.Button(btn_frame, text='Старт', width=12, command=self.on_start)
        self.start_button.pack(side=tk.LEFT, padx=3)
        self.next_button = tk.Button(btn_frame, text='Шаг', width=12, command=self.on_next)
        self.next_button.pack(side=tk.LEFT, padx=3)
        self.reset_button = tk.Button(btn_frame, text='Сброс', width=12, command=self.on_reset)
        self.reset_button.pack(side=tk.LEFT, padx=3)
        root.grid_rowconfigure(0, weight=1)
        root.grid_columnconfigure(0, weight=1)

    def set_enabled(self, enabled: bool):
        for button in (self.start_button, self.next_button, self.reset_button):
            button.config(state='normal' if enabled else 'disabled')

    def render(self, presentation):
        edges = list(presentation.edges)
        colors = list(presentation.colors)
        vertices = []
        for edge in edges:
            for v in (edge.v1, edge.v2):
                if v not in vertices:
                    vertices.append(v)
        self.tree.delete(*self.tree.get_children())
        for i, vertex in enumerate(vertices):
            color = colors[i] if i < len(colors) else None
            self.tree.insert('', 'end', values=(vertex, color or ''))
        self.set_enabled(presentation.can_step and presentation.phase != 'completed')

    def read_start_input(self):
        from controller import StartInput
        return StartInput(self.graph_var.get(), int(self.colors_var.get()))

    def on_start(self):
        self.root.after(0, lambda: self.root.event_generate('<<Start>>'))

    def on_next(self):
        self.root.after(0, lambda: self.root.event_generate('<<Next>>'))

    def on_reset(self):
        self.root.after(0, lambda: self.root.event_generate('<<Reset>>'))
