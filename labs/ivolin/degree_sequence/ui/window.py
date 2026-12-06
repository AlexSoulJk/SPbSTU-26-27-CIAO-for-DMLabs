"""Tkinter-визуализация двусвязного списка, редукции и готового графа."""
from __future__ import annotations
import math
import tkinter as tk
from tkinter import ttk, messagebox
from ciao.visualization.ui import BaseWindow, UIErrorInfo
from ..contracts import DegreePresentation, RunMode, StartInput, parse_degrees

EXAMPLES = {
    "Графическая (из отчёта)": "2, 2, 2, 3, 3",
    "Невозможная": "3, 3, 1, 1",
    "Нечётная сумма": "1, 1, 1",
    "Одна вершина": "0",
    "Некорректная степень": "3, 0",
    "Полный граф K5": "4, 4, 4, 4, 4",
}
REASONS = {
    "INVALID_DEGREE": "Степень вне допустимого диапазона 0..p−1",
    "ODD_SUM": "Нечётная сумма степеней",
    "DEGREE_EXCEEDS_REMAINING": "Недостаточно доступных соседей",
    "INSUFFICIENT_POSITIVE_DEGREES": "Недостаточно положительных остаточных степеней",
}


class DegreeWindow(ttk.Frame, BaseWindow):
    """Окно критерия степенной последовательности с блокировкой параметров запуска."""
    def __init__(self, master: tk.Misc) -> None:
        """Инициализирует объект, не запуская вычислительный Runtime."""
        super().__init__(master, padding=12)
        self._running_mode = RunMode.STEP
        self._inputs_locked = False
        self._mode = tk.StringVar(value=RunMode.STEP.value)
        self._frame_ms = tk.IntVar(value=280)
        self._example = tk.StringVar(value="Графическая (из отчёта)")
        self._last: DegreePresentation | None = None
        self._build()

    def _build(self) -> None:
        """Создаёт элементы окна и запоминает управляющие виджеты."""
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)
        ttk.Label(self, text="Критерий степенной последовательности — CIAO",
                  font=("TkDefaultFont", 18, "bold")).grid(row=0, column=0, sticky="w", pady=(0, 9))
        top = ttk.LabelFrame(self, text="Исходные данные и режим", padding=8)
        top.grid(row=1, column=0, sticky="ew")
        left = ttk.Frame(top)
        left.pack(side="left", fill="x", expand=True, padx=(0, 12))
        ttk.Label(left, text="Степени вершин (от 1 до 30 чисел)").pack(anchor="w")
        self.degrees = ttk.Entry(left, width=35, font=("TkDefaultFont", 12))
        self.degrees.insert(0, "2, 2, 2, 3, 3")
        self.degrees.pack(fill="x", pady=(3, 8))
        ttk.Label(left, text="Контрольный пример").pack(anchor="w")
        self.examples = ttk.Combobox(left, values=tuple(EXAMPLES),
                                     textvariable=self._example, state="readonly", width=32)
        self.examples.pack(fill="x")
        self.examples.bind("<<ComboboxSelected>>", lambda _e: self._load_example())
        mode = ttk.Frame(top)
        mode.pack(side="left", padx=(0, 13))
        self.mode_buttons: list[ttk.Radiobutton] = []
        for value, label in ((RunMode.STEP, "Пошагово"), (RunMode.AUTOMATIC, "Автоматически")):
            radio = ttk.Radiobutton(mode, text=label, variable=self._mode, value=value.value)
            radio.pack(anchor="w")
            self.mode_buttons.append(radio)
        buttons = ttk.Frame(top)
        buttons.pack(side="left", fill="x", expand=True)
        self.start_button = ttk.Button(buttons, text="Применить / построить")
        self.start_button.pack(fill="x", pady=(0, 5))
        self.next_button = ttk.Button(buttons, text="Шаг ▶")
        self.next_button.pack(fill="x")
        self.next_button.state(["disabled"])
        ttk.Label(buttons, text="Задержка автопоказа, мс").pack(anchor="w", pady=(7, 0))
        tk.Scale(buttons, variable=self._frame_ms, from_=80, to=1000, resolution=20,
                 orient="horizontal", length=200).pack(fill="x")
        self.metrics = ttk.Label(self, text="Введите степени и запустите CIAO Runtime")
        self.metrics.grid(row=2, column=0, sticky="w", pady=7)
        body = ttk.Frame(self)
        body.grid(row=3, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.rowconfigure(1, weight=1)
        ls = ttk.LabelFrame(body, text="Список L: (остаточная степень, вершина) и связи left/right", padding=5)
        ls.grid(row=0, column=0, sticky="ew")
        self.list_canvas = tk.Canvas(ls, bg="white", height=112, highlightthickness=0)
        self.list_canvas.pack(fill="x")
        scroll = ttk.Scrollbar(ls, orient="horizontal", command=self.list_canvas.xview)
        scroll.pack(fill="x")
        self.list_canvas.configure(xscrollcommand=scroll.set)
        self.list_canvas.bind("<Configure>", lambda _e: self._draw_list())
        lower = ttk.Frame(body)
        lower.grid(row=1, column=0, sticky="nsew", pady=(7, 0))
        lower.columnconfigure(0, weight=3)
        lower.columnconfigure(1, weight=2)
        lower.rowconfigure(0, weight=1)
        graph = ttk.LabelFrame(lower, text="Построение рёбер", padding=5)
        graph.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        self.graph_canvas = tk.Canvas(graph, bg="white", highlightthickness=0)
        self.graph_canvas.pack(fill="both", expand=True)
        self.graph_canvas.bind("<Configure>", lambda _e: self._draw_graph())
        details = ttk.LabelFrame(lower, text="Результат и переменные", padding=9)
        details.grid(row=0, column=1, sticky="nsew")
        self.verdict = ttk.Label(details, text="Ожидается запуск", font=("TkDefaultFont", 13, "bold"))
        self.verdict.pack(anchor="w", pady=(0, 8))
        self.vars_label = ttk.Label(details, text="", wraplength=320, justify="left")
        self.vars_label.pack(anchor="w", pady=(0, 8))
        self.edge_label = ttk.Label(details, text="", wraplength=320, justify="left")
        self.edge_label.pack(anchor="w", pady=(0, 8))
        self.reason = ttk.Label(details, text="", wraplength=320, justify="left")
        self.reason.pack(anchor="w")
        self.status = ttk.Label(self, text="Controller и View исполняются настоящим CIAO Runtime")
        self.status.grid(row=4, column=0, sticky="ew", pady=(8, 0))

    def _load_example(self) -> None:
        """Подставляет контрольный набор, только когда редактирование разрешено."""
        if self._inputs_locked:
            return
        self.degrees.delete(0, "end")
        self.degrees.insert(0, EXAMPLES[self._example.get()])

    def _set_inputs_locked(self, locked: bool) -> None:
        """Запрещает редактирование степени, режима и примера до завершения.

        Ползунок скорости не трогаем: задержка читается заново перед каждым кадром.
        Пауза между ручными шагами не означает завершение вычисления.
        """
        self._inputs_locked = locked
        self.degrees.state(["disabled" if locked else "!disabled"])
        for radio in self.mode_buttons:
            radio.state(["disabled" if locked else "!disabled"])
        self.examples.configure(state="disabled" if locked else "readonly")

    def read_start_input(self) -> StartInput:
        # Сначала проверка ввода. При ValueError элементы остаются доступными.
        """Проверяет ввод до запуска и блокирует его до завершения алгоритма."""
        request = StartInput(parse_degrees(self.degrees.get()), RunMode(self._mode.get()))
        self._running_mode = request.mode
        self._set_inputs_locked(True)
        self._last = None
        self.start_button.configure(text="Применить / построить")
        self.start_button.state(["disabled"])
        self.next_button.state(["disabled"])
        self.list_canvas.delete("all")
        self.graph_canvas.delete("all")
        return request

    def frame_delay_ms(self) -> int:
        """Возвращает текущую задержку показа кадра; в ручном режиме нуль."""
        return self._frame_ms.get() if self._running_mode is RunMode.AUTOMATIC else 0

    def render_data(self, presentation: DegreePresentation) -> None:
        """Выдаёт типизированную команду для обновления графического окна."""
        self._last = presentation
        s = presentation.snapshot
        p = len(s.original)
        self.metrics.configure(text=(
            f"p={p}   Σd={sum(s.original)}   Контроллер: {'ЗАВЕРШЕНО' if s.finished else s.phase.value}   "
            f"Controller.tick={s.controller_ticks}   View.tick={presentation.view_ticks}"
        ))
        verdicts = {
            "RUNNING": "Выполняется…", "GRAPHICAL": "Граф существует ✓",
            "NOT_GRAPHICAL": "Граф не существует ✗", "INVALID_INPUT": "Некорректная степень ✗",
        }
        self.verdict.configure(text=verdicts.get(s.verdict, s.verdict))
        self.vars_label.configure(text=(
            f"Проверено степеней: i={s.i}/{p}\n"
            f"Отложена вершина: {s.chosen_id if s.chosen_id is not None else '—'}\n"
            f"Указатель u: {s.target_id if s.target_id is not None else '—'}\n"
            f"Текущая редукция: j={s.j}, d={s.d}\n"
            f"Завершённых раундов: {s.rounds}\n"
            f"Список L: {len(s.remaining)} вершин"
        ))
        self.edge_label.configure(text="Рёбра: " + (", ".join(f"({u},{v})" for u, v in s.edges) or "∅"))
        self.reason.configure(text=REASONS.get(s.reason, ""))
        if s.finished and s.verdict == "GRAPHICAL":
            self.status.configure(text=(
                "Алгоритм завершён: остаточные степени равны нулю, "
                "граф построен. Можно выполнить новый запуск."
            ))
        elif s.finished:
            self.status.configure(text=f"Алгоритм завершён: {s.message}. Можно выполнить новый запуск.")
        else:
            self.status.configure(text=s.message)
        self._draw_list()
        self._draw_graph()
        self.start_button.state(["disabled"])
        self.next_button.state(["disabled"])

    def _draw_list(self) -> None:
        """Рисует двусвязный список с актуальными остаточными степенями."""
        if self._last is None:
            return
        s = self._last.snapshot
        canvas = self.list_canvas
        canvas.delete("all")
        x0, width, gap = 16, 84, 16
        for i, (degree, vertex) in enumerate(s.remaining):
            x = x0 + i * (width + gap)
            if vertex == s.target_id:
                color = "#dbeafe"
            elif vertex == s.chosen_id:
                color = "#fef3c7"
            else:
                color = "#e2e8f0"
            canvas.create_rectangle(x, 15, x+width, 66, fill=color, outline="#94a3b8")
            canvas.create_text(x+width/2, 33, text=f"({degree}, {vertex})",
                               font=("TkDefaultFont", 12, "bold"), fill="#172338")
            canvas.create_text(x+width/2, 51, text=f"v{vertex}", font=("TkDefaultFont", 9), fill="#475569")
            if i:
                canvas.create_line(x-13, 30, x-2, 30, arrow="last", fill="#2563eb")
                canvas.create_line(x-2, 51, x-13, 51, arrow="last", fill="#2563eb")
        if not s.remaining:
            canvas.create_text(35, 40, text="L = ∅", anchor="w", fill="#64748b")
        canvas.configure(scrollregion=(0, 0, max(canvas.winfo_width(), x0+len(s.remaining)*(width+gap)), 100))

    def _draw_graph(self) -> None:
        """Рисует накопленные рёбра между исходными вершинами."""
        if self._last is None:
            return
        s = self._last.snapshot
        c = self.graph_canvas
        c.delete("all")
        p = len(s.original)
        w, h = max(120, c.winfo_width()), max(120, c.winfo_height())
        rad = max(11, min(22, int(min(w,h)/(max(p, 8)))))
        coords = {v: (w/2 + w*.37*math.cos(-math.pi/2 + 2*math.pi*(v-1)/p),
                      h/2 + h*.37*math.sin(-math.pi/2 + 2*math.pi*(v-1)/p))
                  for v in range(1, p+1)}
        for a,b in s.edges:
            c.create_line(*coords[a], *coords[b], fill="#2563eb", width=2.3)
        for v,(x,y) in coords.items():
            color = ("#f59e0b" if v == s.chosen_id else "#2563eb" if v == s.target_id
                     else "#16a34a" if v in s.postponed else "#e2e8f0")
            c.create_oval(x-rad,y-rad,x+rad,y+rad,fill=color,outline="#94a3b8")
            c.create_text(x,y,text=str(v),fill="white" if color!="#e2e8f0" else "#172338",
                          font=("TkDefaultFont",max(10,int(.66*rad)),"bold"))

    def allow_restart(self) -> None:
        """Разблокирует параметры лишь после финального сигнала CIAO Controller."""
        self._set_inputs_locked(False)
        self.start_button.configure(text="Запустить заново")
        self.start_button.state(["!disabled"])

    def allow_step(self) -> None:
        """Разрешает следующий ручной шаг, не снимая блокировку входных данных."""
        self.next_button.state(["!disabled"])

    def show_error(self, error: UIErrorInfo) -> None:
        """Показывает сообщение об ошибке пользователю через диалог Tkinter."""
        messagebox.showerror(error.title, error.message, parent=self)
