from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from ciao.visualization.tkinter_connection import BaseWindow, UIErrorInfo

from ..contracts import KMapInput, UiButtons, UiData, UiStatus


class KMapWindow(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=10)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        top = ttk.Frame(self)
        top.grid(row=0, column=0, sticky="ew", pady=(0, 8))

        ttk.Label(top, text="Число переменных n:").pack(side="left", padx=(0, 5))
        self.n_var = tk.StringVar(value="3")
        self.spin_n = ttk.Spinbox(top, from_=1, to=6, width=4, textvariable=self.n_var)
        self.spin_n.pack(side="left", padx=(0, 12))

        self.btn_start = ttk.Button(top, text="Старт")
        self.btn_next = ttk.Button(top, text="Следующий шаг", state="disabled")
        self.btn_reset = ttk.Button(top, text="Сброс", state="disabled")
        self.btn_finish = ttk.Button(top, text="Завершить")

        self.btn_start.pack(side="left", padx=(0, 5))
        self.btn_next.pack(side="left", padx=(0, 5))
        self.btn_reset.pack(side="left", padx=(0, 5))
        self.btn_finish.pack(side="left")

        info = ttk.LabelFrame(self, text="Параметры", padding=6)
        info.grid(row=1, column=0, sticky="ew", pady=(0, 8))

        self.v_size = tk.StringVar(value="Размер: —")
        self.v_step = tk.StringVar(value="Шаг: 0")
        self.v_idx = tk.StringVar(value="(i, j): —")
        self.v_gray = tk.StringVar(value="G(i), G(j): —")
        self.v_val = tk.StringVar(value="Минтерм: —")

        for col, var in enumerate((self.v_size, self.v_step, self.v_idx, self.v_gray, self.v_val)):
            ttk.Label(info, textvariable=var).grid(row=0, column=col, padx=8, sticky="w")

        box_map = ttk.LabelFrame(self, text="Карта Карно (матрица минтермов M)", padding=6)
        box_map.grid(row=2, column=0, sticky="nsew")
        box_map.columnconfigure(0, weight=1)
        box_map.rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(box_map, width=620, height=380, bg="white")
        self.canvas.grid(row=0, column=0, sticky="nsew")


        self.v_status = tk.StringVar(value="Выберите n.")
        ttk.Label(self, textvariable=self.v_status).grid(row=3, column=0, sticky="w", pady=(6, 0))

    def read_input(self) -> KMapInput:
        try:
            n = int(self.n_var.get().strip())
        except ValueError:
            n = 3
        n = max(1, min(n, 6))
        self.n_var.set(str(n))
        return KMapInput(n=n)

    def _draw_map(self, data: UiData) -> None:
        self.canvas.delete("all")
        if data.r <= 0 or data.c <= 0:
            return

        cw = max(self.canvas.winfo_width(), 600)
        ch = max(self.canvas.winfo_height(), 360)
        pad = 20

        cell_w = min(84, (cw - pad * 2) // (data.c + 1))
        cell_h = min(56, (ch - pad * 2) // (data.r + 1))
        total_w = cell_w * (data.c + 1)
        total_h = cell_h * (data.r + 1)
        x0 = (cw - total_w) // 2
        y0 = (ch - total_h) // 2

        self.canvas.create_rectangle(x0, y0, x0 + cell_w, y0 + cell_h, fill="#eeeeee", outline="#9e9e9e")
        self.canvas.create_text(
            x0 + cell_w / 2, y0 + cell_h / 2,
            text="G(i) \\ G(j)", font=("Segoe UI", 9, "bold"), fill="#424242",
        )

        for j, code in enumerate(data.col_codes):
            x = x0 + (j + 1) * cell_w
            self.canvas.create_rectangle(x, y0, x + cell_w, y0 + cell_h, fill="#e3f2fd", outline="#90caf9")
            self.canvas.create_text(
                x + cell_w / 2, y0 + cell_h / 2,
                text=code, font=("Consolas", 10, "bold"), fill="#0d47a1",
            )

        for i, r_code in enumerate(data.row_codes):
            y = y0 + (i + 1) * cell_h
            self.canvas.create_rectangle(x0, y, x0 + cell_w, y + cell_h, fill="#e3f2fd", outline="#90caf9")
            self.canvas.create_text(
                x0 + cell_w / 2, y + cell_h / 2,
                text=r_code or "—", font=("Consolas", 10, "bold"), fill="#0d47a1",
            )

            for j in range(data.c):
                x = x0 + (j + 1) * cell_w
                val = data.matrix[i][j]
                is_cur = (i == data.cur_i and j == data.cur_j)

                if is_cur:
                    bg, border, w = "#c8e6c9", "#2e7d32", 2.5
                elif val:
                    bg, border, w = "#f1f8e9", "#aed581", 1.2
                else:
                    bg, border, w = "#ffffff", "#bdbdbd", 1.0

                self.canvas.create_rectangle(x, y, x + cell_w, y + cell_h, fill=bg, outline=border, width=w)
                if val:
                    self.canvas.create_text(
                        x + cell_w / 2, y + cell_h / 2,
                        text=val, font=("Consolas", 10, "bold" if is_cur else "normal"),
                        fill="#1b5e20" if is_cur else "#212121",
                    )

    def show_data(self, data: UiData) -> None:
        self.v_size.set(f"Размер: {data.r}x{data.c} (k={data.k})")
        self.v_step.set(f"Шаг: {data.step}/{data.r * data.c}")
        if data.cur_i is not None and data.cur_j is not None:
            self.v_idx.set(f"(i, j): ({data.cur_i}, {data.cur_j})")
            self.v_gray.set(f"G(i)={data.g_i or '—'}, G(j)={data.g_j}")
            self.v_val.set(f"Минтерм: {data.val}")
        else:
            self.v_idx.set("(i, j): —")
            self.v_gray.set("G(i), G(j): —")
            self.v_val.set("Минтерм: —")

        self._draw_map(data)

    def show_btns(self, btns: UiButtons) -> None:
        self.btn_start.configure(state="normal" if btns.start else "disabled")
        self.spin_n.configure(state="normal" if btns.inp else "disabled")
        self.btn_next.configure(state="normal" if btns.next else "disabled")
        self.btn_reset.configure(state="normal" if btns.reset else "disabled")
        self.btn_finish.configure(state="normal" if btns.finish else "disabled")

    def show_status(self, st: UiStatus) -> None:
        self.v_status.set(st.text)

    def show_error(self, error: UIErrorInfo) -> None:
        """Показывает сообщение об ошибке в статусе и всплывающем окне."""
        msg = getattr(error, "message", str(error))
        self.v_status.set(f"Ошибка: {msg}")
        messagebox.showerror("Ошибка", msg)

__all__ = ["KMapWindow"]