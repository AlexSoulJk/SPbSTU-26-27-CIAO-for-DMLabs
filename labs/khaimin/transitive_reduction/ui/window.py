from __future__ import annotations

import math
import tkinter as tk
from tkinter import messagebox, ttk

from ciao.visualization import BaseWindow, UIErrorInfo

from ..contracts import (
    ControlsPresentation,
    ReductionPhase,
    ReductionSnapshot,
    StartInput,
    StatusPresentation,
    TicksPresentation,
)

EXAMPLE_MATRIX = (
    "0 1 1 1 0 1\n"
    "0 0 0 1 1 0\n"
    "0 0 0 1 0 0\n"
    "0 0 0 0 1 0\n"
    "0 0 0 0 0 1\n"
    "0 0 0 0 0 0"
)


def _has_cycle(adj: list[list[int]]) -> bool:
    n = len(adj)
    color = [0] * n

    def dfs(u: int) -> bool:
        color[u] = 1
        for v in range(n):
            if adj[u][v]:
                if color[v] == 1:
                    return True
                if color[v] == 0 and dfs(v):
                    return True
        color[u] = 2
        return False

    return any(color[i] == 0 and dfs(i) for i in range(n))


def parse_adjacency_matrix(text: str) -> tuple[tuple[int, ...], ...]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not 1 <= len(lines) <= 10:
        raise ValueError("Размер матрицы должен быть от 1 до 10")
    size = len(lines)
    rows: list[list[int]] = []
    for row_num, line in enumerate(lines, 1):
        tokens = line.replace(",", " ").split()
        if len(tokens) != size:
            raise ValueError(f"Строка {row_num}: ожидается {size} значений (0 или 1)")
        row: list[int] = []
        for token in tokens:
            if token not in {"0", "1"}:
                raise ValueError(f"Строка {row_num}: допустимы только 0 и 1, получено «{token}»")
            row.append(int(token))
        if row[row_num - 1] == 1:
            raise ValueError(f"Вершина {row_num} имеет петлю: граф должен быть ациклическим")
        rows.append(row)
    if _has_cycle(rows):
        raise ValueError("В графе обнаружен ориентированный цикл: требуется ациклический орграф")
    return tuple(tuple(r) for r in rows)


class TransRedWindow(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=12)
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)

        top = ttk.Frame(self)
        top.grid(row=0, column=0, columnspan=2, sticky="ew")
        top.columnconfigure(0, weight=1)

        ttk.Label(
            top,
            text="Матрица смежности A ациклического орграфа (0 и 1 по строкам):",
        ).grid(row=0, column=0, sticky="w")
        self.matrix_input = tk.Text(top, width=36, height=7, font=("Consolas", 10))
        self.matrix_input.grid(row=1, column=0, sticky="ew", pady=(4, 8))
        self.matrix_input.insert("1.0", EXAMPLE_MATRIX)

        controls = ttk.Frame(top)
        controls.grid(row=2, column=0, sticky="w")
        self.start_button = ttk.Button(controls, text="Начать")
        self.start_button.grid(row=0, column=0, padx=(0, 8))
        self.next_button = ttk.Button(controls, text="Следующий шаг", state="disabled")
        self.next_button.grid(row=0, column=1, padx=(0, 8))
        self.auto_button = ttk.Button(controls, text="До конца", state="disabled")
        self.auto_button.grid(row=0, column=2, padx=(0, 8))
        self.reset_button = ttk.Button(controls, text="Сброс")
        self.reset_button.grid(row=0, column=3)

        status_bar = ttk.Frame(self)
        status_bar.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 6))
        status_bar.columnconfigure(0, weight=1)
        self.status_label = ttk.Label(status_bar, font=("TkDefaultFont", 10, "bold"))
        self.status_label.grid(row=0, column=0, sticky="w")
        self.ticks_label = ttk.Label(status_bar, font=("TkDefaultFont", 10))
        self.ticks_label.grid(row=0, column=1, sticky="e", padx=(12, 0))

        self.canvas = tk.Canvas(self, width=420, height=300, background="white", relief="solid", borderwidth=1)
        self.canvas.grid(row=2, column=0, sticky="nsew", padx=(0, 10), pady=4)

        grid_box = ttk.Frame(self)
        grid_box.grid(row=2, column=1, sticky="nw", pady=4)
        self.frame_a = ttk.LabelFrame(grid_box, text="A — смежность", padding=4)
        self.frame_a.grid(row=0, column=0, padx=4, pady=4, sticky="n")
        self.frame_c = ttk.LabelFrame(grid_box, text="C — замыкание", padding=4)
        self.frame_c.grid(row=0, column=1, padx=4, pady=4, sticky="n")
        self.frame_alt = ttk.LabelFrame(grid_box, text="Alt — пути длины ≥ 2", padding=4)
        self.frame_alt.grid(row=1, column=0, padx=4, pady=4, sticky="n")
        self.frame_r = ttk.LabelFrame(grid_box, text="R — редукция", padding=4)
        self.frame_r.grid(row=1, column=1, padx=4, pady=4, sticky="n")

        self._cells_a: dict[tuple[int, int], tk.Label] = {}
        self._cells_c: dict[tuple[int, int], tk.Label] = {}
        self._cells_alt: dict[tuple[int, int], tk.Label] = {}
        self._cells_r: dict[tuple[int, int], tk.Label] = {}
        self.reset()

    def reset(self) -> None:
        self.canvas.delete("all")
        for frame, cells in (
            (self.frame_a, self._cells_a),
            (self.frame_c, self._cells_c),
            (self.frame_alt, self._cells_alt),
            (self.frame_r, self._cells_r),
        ):
            self._draw_matrix(frame, cells, (), {})
        self.render_ticks(TicksPresentation(0))
        self.render_status(StatusPresentation("Введите матрицу смежности ациклического графа и нажмите «Начать»"))
        self.render_controls(ControlsPresentation(True, False, False))

    def read_start_input(self) -> StartInput:
        return StartInput(parse_adjacency_matrix(self.matrix_input.get("1.0", "end")))

    def render_controls(self, controls: ControlsPresentation) -> None:
        self.matrix_input.configure(
            state="normal" if controls.start_enabled else "disabled",
            background="white" if controls.start_enabled else "#f0f0f0",
        )
        self.start_button.configure(state="normal" if controls.start_enabled else "disabled")
        self.next_button.configure(state="normal" if controls.next_enabled else "disabled")
        self.auto_button.configure(state="normal" if controls.auto_enabled else "disabled")

    @staticmethod
    def _draw_matrix(
        frame: ttk.LabelFrame,
        cells: dict[tuple[int, int], tk.Label],
        matrix: tuple[tuple[int, ...], ...],
        highlights: dict[tuple[int, int], str],
    ) -> None:
        size = len(matrix)
        if len(cells) != size * size:
            for child in frame.winfo_children():
                child.destroy()
            cells.clear()
            for col in range(size):
                tk.Label(frame, text=str(col + 1), width=3, fg="#555").grid(row=0, column=col + 1)
            for row in range(size):
                tk.Label(frame, text=str(row + 1), width=2, fg="#555").grid(row=row + 1, column=0)
                for col in range(size):
                    lbl = tk.Label(frame, width=3, relief="solid", borderwidth=1, font=("Consolas", 10))
                    lbl.grid(row=row + 1, column=col + 1, padx=1, pady=1)
                    cells[row, col] = lbl
        for r_idx, row_vals in enumerate(matrix):
            for c_idx, val in enumerate(row_vals):
                default_bg = "#e8f5e9" if val == 1 else "white"
                bg = highlights.get((r_idx, c_idx), default_bg)
                cells[r_idx, c_idx].configure(text=str(val), bg=bg)

    def render_matrices(self, snapshot: ReductionSnapshot) -> None:
        n = len(snapshot.adjacency)
        hl_c: dict[tuple[int, int], str] = {}
        hl_alt: dict[tuple[int, int], str] = {}
        hl_r: dict[tuple[int, int], str] = {}

        if snapshot.phase is ReductionPhase.COPY and 1 <= snapshot.i <= n:
            for col in range(n):
                hl_c[(snapshot.i - 1, col)] = "#bbdefb"
        elif snapshot.phase is ReductionPhase.CLOSURE and 1 <= snapshot.k <= n:
            for idx in range(n):
                hl_c[(snapshot.k - 1, idx)] = "#ffe0b2"
                hl_c[(idx, snapshot.k - 1)] = "#ffe0b2"
        elif snapshot.phase is ReductionPhase.REACH2 and 1 <= snapshot.i <= n:
            for col in range(n):
                hl_alt[(snapshot.i - 1, col)] = "#bbdefb"
        elif snapshot.phase is ReductionPhase.RESULT and 1 <= snapshot.i <= n:
            for col in range(n):
                if snapshot.adjacency[snapshot.i - 1][col] and not snapshot.reduction[snapshot.i - 1][col]:
                    hl_r[(snapshot.i - 1, col)] = "#ffcdd2"
                elif snapshot.reduction[snapshot.i - 1][col]:
                    hl_r[(snapshot.i - 1, col)] = "#c8e6c9"

        self._draw_matrix(self.frame_a, self._cells_a, snapshot.adjacency, {})
        self._draw_matrix(self.frame_c, self._cells_c, snapshot.closure, hl_c)
        self._draw_matrix(self.frame_alt, self._cells_alt, snapshot.reach2, hl_alt)
        self._draw_matrix(self.frame_r, self._cells_r, snapshot.reduction, hl_r)

    def render_graph(self, snapshot: ReductionSnapshot) -> None:
        self.canvas.delete("all")
        n = len(snapshot.adjacency)
        if n == 0:
            return
        cx, cy, rad = 210, 145, 110
        pts = [
            (
                cx + rad * math.cos(2 * math.pi * idx / n - math.pi / 2),
                cy + rad * math.sin(2 * math.pi * idx / n - math.pi / 2),
            )
            for idx in range(n)
        ]
        for u in range(n):
            for v in range(n):
                if not snapshot.adjacency[u][v]:
                    continue
                x1, y1 = pts[u]
                x2, y2 = pts[v]
                dx, dy = x2 - x1, y2 - y1
                dist = math.hypot(dx, dy)
                if dist < 1e-6:
                    continue
                ux, uy = dx / dist, dy / dist
                is_redundant = False
                if snapshot.phase is ReductionPhase.REACH2 and u < snapshot.i and snapshot.reach2[u][v]:
                    is_redundant = True
                elif snapshot.phase is ReductionPhase.RESULT and u < snapshot.i and not snapshot.reduction[u][v]:
                    is_redundant = True

                color = "#d32f2f" if is_redundant else "#2e7d32" if (snapshot.phase is ReductionPhase.RESULT and u < snapshot.i) else "#555555"
                dash = (5, 3) if is_redundant else ()
                self.canvas.create_line(
                    x1 + ux * 18,
                    y1 + uy * 18,
                    x2 - ux * 18,
                    y2 - uy * 18,
                    fill=color,
                    width=2,
                    dash=dash,
                    arrow=tk.LAST,
                )

        for idx, (x, y) in enumerate(pts):
            active = (
                (snapshot.phase in (ReductionPhase.COPY, ReductionPhase.REACH2, ReductionPhase.RESULT) and idx + 1 == snapshot.i)
                or (snapshot.phase is ReductionPhase.CLOSURE and idx + 1 == snapshot.k)
            )
            fill = "#ffcc80" if active else "#e3f2fd"
            self.canvas.create_oval(x - 18, y - 18, x + 18, y + 18, fill=fill, outline="#333", width=1.5)
            self.canvas.create_text(x, y, text=str(idx + 1), font=("TkDefaultFont", 10, "bold"))

        self.canvas.create_text(
            210,
            286,
            text="Пунктир красным — избыточные дуги; зелёные — дуги редукции R",
            fill="#555",
            font=("TkDefaultFont", 8),
        )

    def render_status(self, status: StatusPresentation) -> None:
        self.status_label.configure(text=status.text)

    def render_ticks(self, ticks: TicksPresentation) -> None:
        self.ticks_label.configure(text=f"Вычислительные тики: {ticks.ticks}")

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(error.title, error.message)
