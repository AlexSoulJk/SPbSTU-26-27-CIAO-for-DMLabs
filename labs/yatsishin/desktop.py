import tkinter as tk
from tkinter import ttk

from ciao import FactoryPayloadSource, Runtime, StepStatus, TraceEvent
from ciao.visualization import BaseWindow
from ciao.visualization.tkinter_connection import TkConnection
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure


class Window(BaseWindow):
    def __init__(self, root, spec, present):
        self.spec = spec
        self.present = present
        root.title(spec.TITLE)
        root.geometry("1000x720")
        pane = ttk.Frame(root, padding=12)
        pane.pack(fill="both", expand=True)
        ttk.Label(pane, text=spec.TITLE, font=("TkDefaultFont", 16, "bold")).pack(anchor="w")
        ttk.Label(pane, text=spec.HELP, wraplength=950).pack(anchor="w", pady=5)
        self.input = tk.Text(pane, height=8, width=65)
        self.input.pack(fill="x")
        row = ttk.Frame(pane)
        row.pack(fill="x", pady=6)
        self.example = ttk.Button(row, text="Загрузить пример", command=self.load_example)
        self.start = ttk.Button(row, text="Старт")
        self.next = ttk.Button(row, text="Следующий шаг")
        self.run_all = ttk.Button(row, text="До конца")
        self.reset = ttk.Button(row, text="Сброс")
        for button in (self.example, self.start, self.next, self.run_all, self.reset):
            button.pack(side="left", padx=3)
        self.status = tk.StringVar()
        ttk.Label(pane, textvariable=self.status, wraplength=940).pack(anchor="w")
        self.ticks = tk.IntVar(value=0)
        counters = ttk.Frame(pane)
        counters.pack(fill="x")
        ttk.Label(counters, text="Вычислительные тики").pack(side="left")
        ttk.Label(counters, textvariable=self.ticks).pack(side="left", padx=8)
        self.plot = ttk.Frame(pane)
        self.plot.pack(fill="both", expand=True)
        self.figure = Figure(figsize=(6, 3.8), layout="constrained")
        self.axes = self.figure.subplots()
        self.canvas = FigureCanvasTkAgg(self.figure, master=self.plot)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        table_area = ttk.Frame(pane)
        table_area.pack(fill="x")
        self.table = ttk.Treeview(table_area, show="headings", height=5)
        scroll = ttk.Scrollbar(table_area, command=self.table.yview)
        scroll.pack(side="right", fill="y")
        self.table.configure(yscrollcommand=scroll.set)
        self.table.pack(fill="x", expand=True)
        self.load_example()

    def load_example(self):
        self.input.delete("1.0", "end")
        self.input.insert("1.0", self.spec.EXAMPLE)

    def read(self):
        return self.spec.parse(self.input.get("1.0", "end"))

    def busy(self):
        for widget in (self.input, self.example, self.start, self.next, self.run_all):
            widget.configure(state="disabled")
        self.status.set("Вычисление…")

    def clear(self):
        self.input.configure(state="normal")
        self.example.configure(state="normal")
        self.start.configure(state="normal")
        self.next.configure(state="disabled")
        self.run_all.configure(state="normal")
        self.status.set("Введите данные или загрузите пример.")
        self.ticks.set(0)
        self.table.delete(*self.table.get_children())
        self.table.configure(columns=())
        self.axes.clear()
        self.axes.set_axis_off()
        self.canvas.draw_idle()

    def render(self, frame, ticks):
        self.axes.clear()
        status, columns, rows = self.present(frame, self.axes)
        self.status.set(status)
        self.ticks.set(ticks)
        self.canvas.draw_idle()
        self.table.delete(*self.table.get_children())
        self.table.configure(columns=columns)
        for column in columns:
            self.table.heading(column, text=column)
            self.table.column(column, width=125, minwidth=40, anchor="center")
        for row in rows:
            self.table.insert("", "end", values=row)
        state = "disabled" if frame.final else "normal"
        self.next.configure(state=state)
        self.run_all.configure(state=state)

    def show_error(self, error):
        self.status.set(error.message)

    def renew_buttons(self):
        # У нового Runtime свои Tk-привязки. Удаление прежних виджетов
        # освобождает также зарегистрированные в Tcl команды кнопок.
        row = self.start.master
        self.start.destroy()
        self.next.destroy()
        self.run_all.destroy()
        self.start = ttk.Button(row, text="Старт")
        self.next = ttk.Button(row, text="Следующий шаг")
        self.run_all = ttk.Button(row, text="До конца")
        for button in (self.start, self.next, self.run_all):
            button.pack(side="left", padx=3, before=self.reset)


class FrameConnection(TkConnection):
    """Блокирует кнопки вычислений и ведёт счёт тиков текущего запуска."""

    def __init__(self, root, runtime, window):
        super().__init__(root, runtime, window)
        self.ticks = 0
        self._tick_subscription = runtime.subscribe(self._count_tick)

    def _count_tick(self, event: TraceEvent) -> None:
        if (
            event.status is StepStatus.PROCESSED
            and event.operation == "tick"
            and event.object_name in ("controller", "selector", "remover")
        ):
            self.ticks += 1

    def render_frame(self, frame) -> None:
        self._window.render(frame, self.ticks)

    def _dispose_platform(self):
        self._tick_subscription.dispose()
        super()._dispose_platform()

    def _request_processing(self):
        self._window.busy()
        super()._request_processing()


def connect(root, window, spec, view_type, build_program):
    program, view = build_program()
    connection = FrameConnection(root, Runtime(program), window)
    connection.bind_event(window.start, (view, view_type.start_clicked),
                          payload_source=FactoryPayloadSource(spec.Input, window.read))
    connection.bind_event(window.next, (view, view_type.next_clicked))
    connection.bind_event(window.run_all, (view, view_type.run_all_clicked),
                          payload_source=FactoryPayloadSource(spec.Input, window.read))
    connection.bind_command((view, view_type.render), connection.render_frame)
    return connection


def launch(spec, view_type, build_program, present):
    root = tk.Tk()
    window = Window(root, spec, present)
    connection = connect(root, window, spec, view_type, build_program)

    def reset():
        nonlocal connection
        connection.dispose()
        window.renew_buttons()
        window.clear()
        connection = connect(root, window, spec, view_type, build_program)

    window.clear()
    window.reset.configure(command=reset)
    root.mainloop()
