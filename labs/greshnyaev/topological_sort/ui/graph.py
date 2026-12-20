"""Рисунок диаграммы Хассе для текущего состояния топологической сортировки."""

from __future__ import annotations

import math
import tkinter as tk

from .theme import (
    ACCENT,
    ACCENT_SOFT,
    FONT,
    INK,
    LINE,
    MUTED,
    SURFACE,
    TEAL,
    TEAL_SOFT,
)
from ..contracts import TopologicalDataPresentation, relation_cell


class TopologyGraph(tk.Canvas):
    """Показывает частичный порядок, выдачу W и только что выбранный m."""

    def __init__(self, master: tk.Misc, *, width: int = 820, height: int = 190) -> None:
        super().__init__(
            master,
            width=width,
            height=height,
            background=SURFACE,
            highlightthickness=0,
            bd=0,
        )
        self._presentation: TopologicalDataPresentation | None = None
        self._fallback_width = width
        self._fallback_height = height
        self.bind("<Configure>", self._on_configure)

    def render(self, presentation: TopologicalDataPresentation) -> None:
        self._presentation = presentation
        self._draw()

    def _on_configure(self, _event: tk.Event[tk.Misc]) -> None:
        self._draw()

    @staticmethod
    def _covers(presentation: TopologicalDataPresentation) -> list[tuple[int, int]]:
        """Рёбра Хассе: x ≺ y без промежуточного z (x ≺ z ≺ y)."""

        n = presentation.n
        relation = presentation.relation
        covers: list[tuple[int, int]] = []
        for x in range(1, n + 1):
            for y in range(1, n + 1):
                if x == y or relation_cell(relation, n, x, y) != 1:
                    continue
                has_between = any(
                    z not in (x, y)
                    and relation_cell(relation, n, x, z) == 1
                    and relation_cell(relation, n, z, y) == 1
                    for z in range(1, n + 1)
                )
                if not has_between:
                    covers.append((x, y))
        return covers

    def _draw(self) -> None:
        self.delete("all")
        presentation = self._presentation
        width = max(self.winfo_width(), self._fallback_width)
        height = max(self.winfo_height(), self._fallback_height)
        if presentation is None or presentation.n < 1 or not presentation.relation:
            self.create_text(
                width // 2,
                height // 2,
                text="Введите частичный порядок и запустите сортировку",
                fill=MUTED,
                font=(FONT, 10),
            )
            return

        n = presentation.n
        relation = presentation.relation
        levels = {
            x: sum(
                1
                for y in range(1, n + 1)
                if y != x and relation_cell(relation, n, y, x) == 1
            )
            for x in range(1, n + 1)
        }
        max_level = max(levels.values())
        nodes_at_level: dict[int, list[int]] = {}
        for value in range(1, n + 1):
            nodes_at_level.setdefault(levels[value], []).append(value)

        positions: dict[int, tuple[float, float]] = {}
        if max_level == 0:
            step = (width - 90) / max(1, n)
            for index, value in enumerate(range(1, n + 1)):
                positions[value] = (45 + step * (index + 0.5), height * 0.55)
        else:
            step_x = (width - 110) / max_level
            for level, values in nodes_at_level.items():
                values = sorted(values)
                usable_high = height - 65
                for index, value in enumerate(values):
                    y = 40 + usable_high * (index + 1) / (len(values) + 1)
                    positions[value] = (55 + level * step_x, y)

        covers = self._covers(presentation)
        for x, y in covers:
            x0, y0 = positions[x]
            x1, y1 = positions[y]
            dx, dy = x1 - x0, y1 - y0
            distance = math.hypot(dx, dy)
            if distance < 12:
                continue
            ux, uy = dx / distance, dy / distance
            start = (x0 + 24 * ux, y0 + 19 * uy)
            end = (x1 - 29 * ux, y1 - 23 * uy)
            self.create_line(
                *start,
                *end,
                fill="#98A2B3",
                width=2,
                arrow=tk.LAST,
                arrowshape=(9, 11, 4),
                capstyle=tk.ROUND,
            )

        if not covers and n > 1:
            self.create_text(
                12,
                14,
                anchor="nw",
                text="Рёбер нет: все элементы несравнимы",
                fill=MUTED,
                font=(FONT, 8),
            )
        else:
            self.create_text(
                12,
                14,
                anchor="nw",
                text="Диаграмма Хассе: x → y означает x ≺ y",
                fill=MUTED,
                font=(FONT, 8),
            )

        issued = {value: index + 1 for index, value in enumerate(presentation.result)}
        for value in range(1, n + 1):
            x, y = positions[value]
            half_width, half_height = 23, 19
            is_issued = value in issued
            is_current = presentation.w > 0 and value == presentation.m
            fill = TEAL_SOFT if is_issued else "#F8FAFD"
            outline = TEAL if is_issued else LINE
            line_width = 2 if is_issued else 1
            if is_current:
                fill = ACCENT_SOFT
                outline = ACCENT
                line_width = 3
            self._rounded_rectangle(
                x - half_width,
                y - half_height,
                x + half_width,
                y + half_height,
                12,
                fill=fill,
                outline=outline,
                width=line_width,
            )
            self.create_text(
                x,
                y,
                text=str(value),
                fill=INK,
                font=(FONT, 14, "bold"),
            )
            if is_issued:
                order = issued[value]
                bx, by = x + 20, y - 18
                self.create_oval(
                    bx - 10,
                    by - 10,
                    bx + 10,
                    by + 10,
                    fill=outline,
                    outline=SURFACE,
                    width=2,
                )
                self.create_text(
                    bx,
                    by,
                    text=str(order),
                    fill="#FFFFFF",
                    font=(FONT, 8, "bold"),
                )
            if is_current:
                self.create_text(
                    x - half_width,
                    y - half_height - 10,
                    text="m",
                    fill=ACCENT,
                    font=(FONT, 9, "bold"),
                )

        self.create_text(
            width - 10,
            14,
            anchor="ne",
            text=f"k = {presentation.k} · w = {presentation.w}",
            fill=MUTED,
            font=(FONT, 8),
        )

    def _rounded_rectangle(
        self,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        radius: float,
        **options,
    ) -> int:
        points = (
            x0 + radius, y0,
            x1 - radius, y0,
            x1, y0,
            x1, y0 + radius,
            x1, y1 - radius,
            x1, y1,
            x1 - radius, y1,
            x0 + radius, y1,
            x0, y1,
            x0, y1 - radius,
            x0, y0 + radius,
            x0, y0,
        )
        return self.create_polygon(points, smooth=True, splinesteps=20, **options)


__all__ = ["TopologyGraph"]
