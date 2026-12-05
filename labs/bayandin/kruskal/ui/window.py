from __future__ import annotations

import math
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox, ttk
from ciao.visualization.tkinter_connection import BaseWindow, UIErrorInfo

from ..contracts import Edge, GraphData, Res, UiButtons, UiData, UiStatus

DEFAULT_GRAPH = (
    "4 5 15\n"
    "1 2 7\n"
    "5 7 9\n"
    "2 3 8\n"
    "1 4 5\n"
    "6 7 11\n"
    "4 6 6\n"
    "2 5 7\n"
    "1 6 14\n"
    "3 5 5\n"
    "2 4 9\n"
    "5 6 8"
)


class KruskalWindow(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=10)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)

        top = ttk.Frame(self)
        top.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        self.btn_start = ttk.Button(top, text="Старт")
        self.btn_next = ttk.Button(top, text="Следующий шаг", state="disabled")
        self.btn_reset = ttk.Button(top, text="Сброс", state="disabled")
        self.btn_finish = ttk.Button(top, text="Завершить")

        self.btn_start.pack(side="left", padx=(0, 5))
        self.btn_next.pack(side="left", padx=(0, 5))
        self.btn_reset.pack(side="left", padx=(0, 5))
        self.btn_finish.pack(side="left")

        left = ttk.Frame(self)
        left.grid(row=1, column=0, sticky="ns", padx=(0, 10))

        box_in = ttk.LabelFrame(left, text="Рёбра (u v w)", padding=6)
        box_in.pack(fill="x", pady=(0, 8))
        self.txt_in = tk.Text(box_in, width=20, height=7)
        self.txt_in.insert("1.0", DEFAULT_GRAPH)
        self.txt_in.pack(fill="x")

        box_info = ttk.LabelFrame(left, text="Параметры", padding=6)
        box_info.pack(fill="x", pady=(0, 8))
        self.v_step = tk.StringVar(value="Шаг: 0")
        self.v_k = tk.StringVar(value="k: 0")
        self.v_cnt = tk.StringVar(value="|T|: 0")
        self.v_w = tk.StringVar(value="Вес T: 0")
        for var in (self.v_step, self.v_k, self.v_cnt, self.v_w):
            ttk.Label(box_info, textvariable=var).pack(anchor="w")

        box_list = ttk.LabelFrame(left, text="Список E", padding=6)
        box_list.pack(fill="both", expand=True)
        self.txt_list = tk.Text(box_list, width=22, height=10, state="disabled")
        self.txt_list.pack(fill="both", expand=True)

        box_graph = ttk.LabelFrame(self, text="Граф и остов T", padding=6)
        box_graph.grid(row=1, column=1, sticky="nsew")
        box_graph.columnconfigure(0, weight=1)
        box_graph.rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(box_graph, width=460, height=360, bg="white")
        self.canvas.grid(row=0, column=0, sticky="nsew")

        ttk.Label(
            box_graph,
            text="Зелёный: остов T | Красный пунктир: цикл | Серый: не проверено",
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))

        self.v_status = tk.StringVar(value="Нажмите «Старт».")
        ttk.Label(self, textvariable=self.v_status).grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(6, 0)
        )

    def read_graph(self) -> GraphData:
        raw = self.txt_in.get("1.0", "end")
        edges: list[Edge] = []
        max_v = 0

        for line_num, line in enumerate(raw.splitlines(), start=1):
            text = line.strip()
            if not text:
                continue

            parts = text.split()
            if len(parts) != 3:
                raise ValueError(
                    f"Строка {line_num}: нужно 3 числа (u v w), получено {len(parts)}."
                )

            try:
                u, v, w = int(parts[0]), int(parts[1]), int(parts[2])
            except ValueError as exc:
                raise ValueError(
                    f"Строка {line_num}: вершины и вес должны быть целыми числами."
                ) from exc

            if u <= 0 or v <= 0:
                raise ValueError(
                    f"Строка {line_num}: номера вершин должны быть больше 0."
                )
            if u == v:
                raise ValueError(
                    f"Строка {line_num}: петля ({u}, {v}) не допускается."
                )

            edges.append(Edge(u=u, v=v, w=w))
            max_v = max(max_v, u, v)

        if not edges:
            raise ValueError("Список рёбер пуст. Введите хотя бы одно ребро.")

        return GraphData(p=max_v, edges=tuple(edges))

    def _draw_graph(self, data: UiData) -> None:
        self.canvas.delete("all")
        if data.p <= 0:
            return

        cw = max(self.canvas.winfo_width(), 440)
        ch = max(self.canvas.winfo_height(), 340)
        cx, cy = cw / 2, ch / 2
        rad = min(cw, ch) * 0.36
        r_node = 18

        pos: dict[int, tuple[float, float]] = {}
        for i in range(1, data.p + 1):
            ang = -math.pi / 2 + 2 * math.pi * (i - 1) / data.p
            pos[i] = (cx + rad * math.cos(ang), cy + rad * math.sin(ang))

        mst_set = set(data.mst)
        skip_set = set(data.skipped)

        for e in data.edges:
            x1, y1 = pos[e.u]
            x2, y2 = pos[e.v]

            color = "#9e9e9e"
            width = 1.5
            dash = None

            if e == data.last_e and data.last_res is Res.ADD:
                color = "#1b5e20"
                width = 4.5
            elif e in mst_set:
                color = "#2e7d32"
                width = 3.0
            elif e in skip_set:
                color = "#b71c1c"
                width = 2.0
                dash = (6, 4)

            if dash:
                self.canvas.create_line(x1, y1, x2, y2, fill=color, width=width, dash=dash)
            else:
                self.canvas.create_line(x1, y1, x2, y2, fill=color, width=width)

            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            self.canvas.create_rectangle(mx - 10, my - 9, mx + 10, my + 9, fill="white", outline="")
            self.canvas.create_text(mx, my, text=str(e.w), fill="#212121", font=("Segoe UI", 9, "bold"))

        for v, (x, y) in pos.items():
            self.canvas.create_oval(
                x - r_node, y - r_node, x + r_node, y + r_node,
                fill="#e3f2fd", outline="#1565c0", width=2,
            )
            self.canvas.create_text(x, y, text=str(v), font=("Segoe UI", 10, "bold"))

    def show_data(self, data: UiData) -> None:
        self.v_step.set(f"Шаг: {data.step}")
        self.v_k.set(f"k: {data.k}")
        self.v_cnt.set(f"|T|: {len(data.mst)}")
        self.v_w.set(f"Вес T: {data.total_w}")

        mst_set = set(data.mst)
        skip_set = set(data.skipped)
        lines: list[str] = []
        for idx, e in enumerate(data.edges, start=1):
            mark = " "
            if e in mst_set:
                mark = "+"
            elif e in skip_set:
                mark = "-"
            elif idx - 1 == data.k:
                mark = ">"
            lines.append(f"{mark} e{idx}: ({e.u},{e.v}) w={e.w}")

        self.txt_list.configure(state="normal")
        self.txt_list.delete("1.0", "end")
        self.txt_list.insert("1.0", "\n".join(lines))
        self.txt_list.configure(state="disabled")

        self._draw_graph(data)

    def show_btns(self, btns: UiButtons) -> None:
        self.btn_start.configure(state="normal" if btns.start else "disabled")
        self.txt_in.configure(state="normal" if btns.inp else "disabled")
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


__all__ = ["KruskalWindow"]