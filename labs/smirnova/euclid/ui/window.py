"""Tkinter Window для визуализации алгоритма Евклида."""



from __future__ import annotations



import tkinter as tk

from dataclasses import dataclass

from tkinter import messagebox, ttk



from ciao.visualization import BaseWindow, UIErrorInfo



from ..contracts import (

    ControlsPresentation,

    DataPresentation,

    ExecutionMode,

    StartInput,

    StatusPresentation,

)



DEFAULT_A = 48

DEFAULT_B = 18





@dataclass(frozen=True, slots=True)

class _InitialWindowConfig:

    data: DataPresentation

    controls: ControlsPresentation

    status: StatusPresentation





_INITIAL_CONFIG = _InitialWindowConfig(

    data=DataPresentation(

        initial_a=0,

        initial_b=0,

        a=0,

        b=0,

        r=None,

        last_a=None,

        last_b=None,

        last_quotient=None,

        step_count=0,

        tick_count=0,

        history=(),

        completed=False,

    ),

    controls=ControlsPresentation(

        show_init=True,

        inputs_enabled=True,

        show_next=False,

        next_enabled=False,

        show_reset=False,

        reset_enabled=False,

        show_finish=False,

        finish_enabled=False,

    ),

    status=StatusPresentation(

        "Введите натуральные числа a и b, выберите режим и нажмите «Начать»"

    ),

)





class _DivisionVisualizer(ttk.LabelFrame):

    """Отображает геометрическое разложение a = q * b + r на Canvas."""



    def __init__(self, master: tk.Misc) -> None:

        super().__init__(master, text="Визуализация деления (a = q * b + r)", padding=8)

        self.columnconfigure(0, weight=1)



        self._canvas = tk.Canvas(

            self,

            height=135,

            bg="#FAFAFA",

            highlightthickness=1,

            highlightbackground="#D0D7DE",

        )

        self._canvas.grid(row=0, column=0, sticky="ew")

        self._last_data: DataPresentation | None = None

        self._canvas.bind("<Configure>", self._on_resize)



    def _on_resize(self, _event: tk.Event[tk.Canvas]) -> None:

        if self._last_data is not None:

            self._redraw(self._last_data)



    def render(self, data: DataPresentation) -> None:

        self._last_data = data

        self._redraw(data)



    def _redraw(self, data: DataPresentation) -> None:

        self._canvas.delete("all")

        width = max(self._canvas.winfo_width(), 640)

        pad_x = 24

        bar_max_w = max(width - 2 * pad_x, 200)



        if data.initial_a == 0 and data.initial_b == 0:

            self._canvas.create_text(

                width / 2,

                67,

                text="Введите числа a и b и нажмите «Начать»",

                fill="#6E7781",

                font=("Segoe UI", 10),

            )

            return



        if data.last_a is None or data.last_b is None or data.last_quotient is None:

            self._draw_pair(data.a, data.b, pad_x, bar_max_w, data.completed)

            return



        a_old = data.last_a

        b_old = data.last_b

        q = data.last_quotient

        r = data.r if data.r is not None else 0

        scale = bar_max_w / max(a_old, b_old, 1)



        # Строка 1: исходное a_old, разбитое на q отрезков по b_old и остаток r

        y1_top, y1_bot = 26, 58

        self._canvas.create_text(

            pad_x,

            13,

            anchor="w",

            text=f"Деление: {a_old} = {q} * {b_old} + {r}",

            font=("Segoe UI", 9, "bold"),

            fill="#1F2328",

        )



        x = float(pad_x)

        q_part_w = q * b_old * scale

        if q > 0 and q <= 18:

            seg_w = b_old * scale

            for _ in range(q):

                self._canvas.create_rectangle(

                    x,

                    y1_top,

                    x + seg_w,

                    y1_bot,

                    fill="#E3F2FD",

                    outline="#1E88E5",

                    width=2,

                )

                if seg_w >= 28:

                    self._canvas.create_text(

                        x + seg_w / 2,

                        (y1_top + y1_bot) / 2,

                        text=str(b_old),

                        font=("Consolas", 9, "bold"),

                        fill="#0D47A1",

                    )

                x += seg_w

        elif q > 18:

            self._canvas.create_rectangle(

                x,

                y1_top,

                x + q_part_w,

                y1_bot,

                fill="#E3F2FD",

                outline="#1E88E5",

                width=2,

            )

            self._canvas.create_text(

                x + q_part_w / 2,

                (y1_top + y1_bot) / 2,

                text=f"{q} * {b_old}",

                font=("Consolas", 9, "bold"),

                fill="#0D47A1",

            )

            x += q_part_w



        if r > 0:

            rem_w = max(r * scale, 18.0)

            self._canvas.create_rectangle(

                x,

                y1_top,

                min(x + rem_w, pad_x + bar_max_w),

                y1_bot,

                fill="#FFF3E0",

                outline="#FB8C00",

                width=2,

            )

            self._canvas.create_text(

                min(x + rem_w / 2, pad_x + bar_max_w - 10),

                (y1_top + y1_bot) / 2,

                text=f"r={r}",

                font=("Consolas", 9, "bold"),

                fill="#E65100",

            )



        # Строка 2: следующая пара (a, b) или найденный НОД

        y2_top, y2_bot = 86, 118

        if data.completed:

            gcd_w = max(data.a * scale, 90.0)

            self._canvas.create_text(

                pad_x,

                73,

                anchor="w",

                text=f"Остаток r = 0 -> алгоритм завершён, найден НОД = {data.a}",

                font=("Segoe UI", 9, "bold"),

                fill="#2E7D32",

            )

            self._canvas.create_rectangle(

                pad_x,

                y2_top,

                min(pad_x + gcd_w, pad_x + bar_max_w),

                y2_bot,

                fill="#E8F5E9",

                outline="#43A047",

                width=2,

            )

            self._canvas.create_text(

                pad_x + min(gcd_w, bar_max_w) / 2,

                (y2_top + y2_bot) / 2,

                text=f"НОД = {data.a}",

                font=("Consolas", 10, "bold"),

                fill="#1B5E20",

            )

        else:

            self._canvas.create_text(

                pad_x,

                73,

                anchor="w",

                text=f"Новая пара для следующего шага: a = {data.a}, b = {data.b}",

                font=("Segoe UI", 9),

                fill="#57606A",

            )

            new_a_w = max(data.a * scale, 48.0)

            new_b_w = max(data.b * scale, 48.0)

            self._canvas.create_rectangle(

                pad_x,

                y2_top,

                min(pad_x + new_a_w, pad_x + bar_max_w),

                y2_top + 14,

                fill="#E3F2FD",

                outline="#1E88E5",

                width=1.5,

            )

            self._canvas.create_text(

                pad_x + min(new_a_w, bar_max_w) + 8,

                y2_top + 7,

                anchor="w",

                text=f"a = {data.a}",

                font=("Consolas", 9),

                fill="#0D47A1",

            )

            self._canvas.create_rectangle(

                pad_x,

                y2_top + 18,

                min(pad_x + new_b_w, pad_x + bar_max_w),

                y2_bot,

                fill="#FFF3E0",

                outline="#FB8C00",

                width=1.5,

            )

            self._canvas.create_text(

                pad_x + min(new_b_w, bar_max_w) + 8,

                y2_top + 25,

                anchor="w",

                text=f"b = {data.b}",

                font=("Consolas", 9),

                fill="#E65100",

            )



    def _draw_pair(

        self,

        a: int,

        b: int,

        pad_x: int,

        bar_max_w: float,

        completed: bool,

    ) -> None:

        max_val = max(a, b, 1)

        scale = (bar_max_w - 80) / max_val



        self._canvas.create_text(

            pad_x,

            16,

            anchor="w",

            text=(

                f"Результат сразу: НОД = {a}"

                if completed

                else f"Исходные числа: a = {a}, b = {b}"

            ),

            font=("Segoe UI", 9, "bold"),

            fill="#2E7D32" if completed else "#1F2328",

        )



        a_w = max(a * scale, 36.0)

        self._canvas.create_rectangle(

            pad_x,

            34,

            pad_x + a_w,

            64,

            fill="#E8F5E9" if completed else "#E3F2FD",

            outline="#43A047" if completed else "#1E88E5",

            width=2,

        )

        self._canvas.create_text(

            pad_x + a_w + 10,

            49,

            anchor="w",

            text=f"a = {a}",

            font=("Consolas", 10, "bold"),

            fill="#1F2328",

        )



        if b > 0:

            b_w = max(b * scale, 36.0)

            self._canvas.create_rectangle(

                pad_x,

                78,

                pad_x + b_w,

                108,

                fill="#FFF3E0",

                outline="#FB8C00",

                width=2,

            )

            self._canvas.create_text(

                pad_x + b_w + 10,

                93,

                anchor="w",

                text=f"b = {b}",

                font=("Consolas", 10, "bold"),

                fill="#1F2328",

            )





class EuclidWindow(ttk.Frame, BaseWindow):

    """Окно визуализации алгоритма Евклида без прямого доступа к Runtime."""



    def __init__(self, master: tk.Misc) -> None:

        super().__init__(master, padding=12)

        self.columnconfigure(0, weight=1)

        self.rowconfigure(3, weight=1)



        self._build_input_section()

        self._build_metrics_section()

        self._build_visualizer_section()

        self._build_history_section()

        self._build_footer_section()

        self._apply_initial_config(_INITIAL_CONFIG)



    def _build_input_section(self) -> None:

        frame = ttk.LabelFrame(self, text="Параметры запуска", padding=8)

        frame.grid(row=0, column=0, sticky="ew")

        frame.columnconfigure(1, weight=1)

        frame.columnconfigure(3, weight=1)

        frame.columnconfigure(5, weight=2)



        ttk.Label(frame, text="Число a:").grid(row=0, column=0, sticky="w")

        self._a_var = tk.StringVar(master=self, value=str(DEFAULT_A))

        self.a_entry = ttk.Entry(frame, textvariable=self._a_var, width=10)

        self.a_entry.grid(row=0, column=1, padx=(6, 14), sticky="ew")



        ttk.Label(frame, text="Число b:").grid(row=0, column=2, sticky="w")

        self._b_var = tk.StringVar(master=self, value=str(DEFAULT_B))

        self.b_entry = ttk.Entry(frame, textvariable=self._b_var, width=10)

        self.b_entry.grid(row=0, column=3, padx=(6, 14), sticky="ew")



        ttk.Label(frame, text="Режим:").grid(row=0, column=4, sticky="w")

        self._mode_var = tk.StringVar(

            master=self,

            value=ExecutionMode.STEP_BY_STEP.value,

        )

        self.mode_box = ttk.Combobox(

            frame,

            state="readonly",

            textvariable=self._mode_var,

            values=tuple(mode.value for mode in ExecutionMode),

            width=18,

        )

        self.mode_box.grid(row=0, column=5, padx=(6, 0), sticky="ew")



    def _build_metrics_section(self) -> None:

        frame = ttk.LabelFrame(self, text="Текущее состояние автомата", padding=8)

        frame.grid(row=1, column=0, sticky="ew", pady=(10, 0))

        for col in range(5):

            frame.columnconfigure(col, weight=1)



        self._a_label = ttk.Label(frame, font=("Segoe UI", 10, "bold"))

        self._b_label = ttk.Label(frame, font=("Segoe UI", 10, "bold"))

        self._r_label = ttk.Label(frame, font=("Segoe UI", 10))

        self._step_label = ttk.Label(frame, font=("Segoe UI", 10))

        self._tick_label = ttk.Label(frame, font=("Segoe UI", 10, "bold"))



        self._a_label.grid(row=0, column=0, sticky="w", padx=4)

        self._b_label.grid(row=0, column=1, sticky="w", padx=4)

        self._r_label.grid(row=0, column=2, sticky="w", padx=4)

        self._step_label.grid(row=0, column=3, sticky="w", padx=4)

        self._tick_label.grid(row=0, column=4, sticky="w", padx=4)



    def _build_visualizer_section(self) -> None:

        self._visualizer = _DivisionVisualizer(self)

        self._visualizer.grid(row=2, column=0, sticky="ew", pady=(10, 0))



    def _build_history_section(self) -> None:

        frame = ttk.LabelFrame(

            self,

            text="История итераций алгоритма Евклида",

            padding=8,

        )

        frame.grid(row=3, column=0, sticky="nsew", pady=(10, 0))

        frame.columnconfigure(0, weight=1)

        frame.rowconfigure(0, weight=1)



        self._history_list = tk.Listbox(

            frame,

            height=7,

            font=("Consolas", 10),

            activestyle="none",

        )

        self._history_list.grid(row=0, column=0, sticky="nsew")



        yscroll = ttk.Scrollbar(

            frame,

            orient="vertical",

            command=self._history_list.yview,

        )

        yscroll.grid(row=0, column=1, sticky="ns")

        self._history_list.configure(yscrollcommand=yscroll.set)



    def _build_footer_section(self) -> None:

        self._status = ttk.Label(self, anchor="center")

        self._status.grid(row=4, column=0, sticky="ew", pady=(10, 6))



        controls = ttk.Frame(self)

        controls.grid(row=5, column=0)

        self.init_button = ttk.Button(controls, text="Начать")

        self.next_button = ttk.Button(controls, text="Следующий шаг")

        self.reset_button = ttk.Button(controls, text="Сброс")

        self.finish_button = ttk.Button(controls, text="Завершить")



        for col, button in enumerate(

            (

                self.init_button,

                self.next_button,

                self.reset_button,

                self.finish_button,

            )

        ):

            button.grid(row=0, column=col, padx=4)



    def _apply_initial_config(self, config: _InitialWindowConfig) -> None:

        self.render_data(config.data)

        self.render_controls(config.controls)

        self.render_status(config.status)



    def read_start_input(self) -> StartInput:

        try:

            a = int(self._a_var.get().strip())

            b = int(self._b_var.get().strip())

        except ValueError as exc:

            raise ValueError("Числа a и b должны быть целыми.") from exc



        if a <= 0 or b < 0:

            raise ValueError(

                "Число a должно быть натуральным (> 0), а b — неотрицательным (>= 0)."

            )



        return StartInput(a=a, b=b, mode=ExecutionMode(self._mode_var.get()))



    def render_data(self, presentation: DataPresentation) -> None:

        a_text = str(presentation.a) if presentation.initial_a > 0 else "—"

        b_text = str(presentation.b) if presentation.initial_a > 0 else "—"

        r_text = "—" if presentation.r is None else str(presentation.r)



        self._a_label.configure(text=f"a = {a_text}")

        self._b_label.configure(text=f"b = {b_text}")

        self._r_label.configure(text=f"r = {r_text}")

        self._step_label.configure(text=f"Итераций (k): {presentation.step_count}")

        self._tick_label.configure(text=f"Проверок (tick): {presentation.tick_count}")



        self._visualizer.render(presentation)



        self._history_list.delete(0, tk.END)

        for rec in presentation.history:

            self._history_list.insert(

                tk.END,

                (

                    f"Шаг {rec.step_index}: {rec.a_before} = "

                    f"{rec.quotient} * {rec.b_before} + {rec.remainder}  "

                    f"->  (a, b) = ({rec.b_before}, {rec.remainder})"

                ),

            )

        if presentation.completed:

            self._history_list.insert(

                tk.END,

                (

                    f"Итог: НОД({presentation.initial_a}, {presentation.initial_b}) = "

                    f"{presentation.a}  (N_tick = k + 1 = {presentation.tick_count})"

                ),

            )

        if self._history_list.size() > 0:

            self._history_list.see(tk.END)



    def render_controls(self, presentation: ControlsPresentation) -> None:

        self._set_button(self.init_button, presentation.show_init, True)

        self._set_button(

            self.next_button,

            presentation.show_next,

            presentation.next_enabled,

        )

        self._set_button(

            self.reset_button,

            presentation.show_reset,

            presentation.reset_enabled,

        )

        self._set_button(

            self.finish_button,

            presentation.show_finish,

            presentation.finish_enabled,

        )

        entry_state = "normal" if presentation.inputs_enabled else "disabled"

        self.a_entry.configure(state=entry_state)

        self.b_entry.configure(state=entry_state)

        self.mode_box.configure(

            state="readonly" if presentation.inputs_enabled else "disabled"

        )



    def render_status(self, presentation: StatusPresentation) -> None:

        self._status.configure(text=presentation.text)



    def show_error(self, error: UIErrorInfo) -> None:

        messagebox.showerror(error.title, error.message, parent=self)



    @staticmethod

    def _set_button(button: ttk.Button, visible: bool, enabled: bool) -> None:

        if visible:

            button.grid()

        else:

            button.grid_remove()

        button.state(["!disabled"] if enabled else ["disabled"])





__all__ = ["EuclidWindow"]
