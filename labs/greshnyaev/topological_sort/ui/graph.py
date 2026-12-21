"""Диаграмма Хассе с уровнями зависимостей сверху вниз."""

from __future__ import annotations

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


EDGE = "#7E8BA0"
EDGE_HALO = "#DDE5F2"


def dependency_levels(
    n: int,
    relation: tuple[int, ...],
) -> dict[int, int]:
    """Длина самой длинной цепочки предшественников; 0 — минимальные элементы."""

    predecessors = {
        x: [
            y
            for y in range(1, n + 1)
            if y != x and relation_cell(relation, n, y, x) == 1
        ]
        for x in range(1, n + 1)
    }
    levels: dict[int, int] = {}

    def depth(value: int) -> int:
        if value in levels:
            return levels[value]
        before = predecessors[value]
        level = 0 if not before else 1 + max(depth(item) for item in before)
        levels[value] = level
        return level

    for value in range(1, n + 1):
        depth(value)
    return levels


class TopologyGraph(tk.Canvas):
    """Рисует уровни сверху вниз, выделяет m и подписывает позиции в W."""

    def __init__(self, master: tk.Misc, *, width: int = 860, height: int = 250) -> None:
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
        self._last_positions: dict[int, tuple[float, float]] = {}
        self._last_levels: dict[int, int] = {}
        self._last_content_height = height
        self.bind("<Configure>", self._on_configure)
        self.bind("<MouseWheel>", self._on_mousewheel)
        self.bind("<Button-4>", self._on_mousewheel)
        self.bind("<Button-5>", self._on_mousewheel)

    def render(self, presentation: TopologicalDataPresentation) -> None:
        self._presentation = presentation
        self._draw()

    def _on_configure(self, _event: tk.Event[tk.Misc]) -> None:
        self._draw()

    def _on_mousewheel(self, event: tk.Event[tk.Misc]) -> str | None:
        first, last = self.yview()
        if first <= 0.0 and last >= 1.0:
            return None
        direction = 0
        if getattr(event, "num", None) == 4:
            direction = -1
        elif getattr(event, "num", None) == 5:
            direction = 1
        elif getattr(event, "delta", 0):
            direction = -1 if event.delta > 0 else 1
        if direction:
            self.yview_scroll(direction * 3, "units")
            return "break"
        return None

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
        actual_width = self.winfo_width()
        actual_height = self.winfo_height()
        view_width = actual_width if actual_width > 1 else self._fallback_width
        view_height = actual_height if actual_height > 1 else self._fallback_height
        width = float(view_width)

        if presentation is None or presentation.n < 1 or not presentation.relation:
            self._last_positions = {}
            self._last_levels = {}
            self._last_content_height = view_height
            self.configure(scrollregion=(0, 0, view_width, view_height))
            self.yview_moveto(0.0)
            self.create_text(
                view_width // 2,
                view_height // 2,
                text="Введите частичный порядок и запустите сортировку",
                fill=MUTED,
                font=(FONT, 10),
            )
            return

        n = presentation.n
        relation = presentation.relation
        levels = dependency_levels(n, relation)
        grouped: dict[int, list[int]] = {}
        for value in range(1, n + 1):
            grouped.setdefault(levels[value], []).append(value)
        max_level = max(levels.values())
        row_count = max_level + 1

        # Высота содержимого не зависит от высоты окна: при нехватке места
        # включается прокрутка, а вершины не сжимаются и не искажаются.
        content_height = float(max(200, 62 + max_level * 70 + 34))
        if content_height <= view_height:
            y_offset = (view_height - content_height) / 2.0
            self.configure(scrollregion=(0, 0, view_width, view_height))
            self.yview_moveto(0.0)
        else:
            y_offset = 0.0
            self.configure(scrollregion=(0, 0, view_width, float(content_height)))

        half_height = 21.0
        margin_x = min(76.0, max(46.0, width * 0.06))
        usable_width = max(1.0, width - 2.0 * margin_x)

        positions: dict[int, tuple[float, float]] = {}
        half_widths: dict[int, float] = {}
        row_y: list[float] = []
        if row_count == 1:
            row_y = [y_offset + content_height * 0.58]
        else:
            first_y = y_offset + 62.0
            last_y = y_offset + content_height - 34.0
            step_y = (last_y - first_y) / (row_count - 1)
            row_y = [first_y + index * step_y for index in range(row_count)]

        for level, values in grouped.items():
            values = sorted(values)
            count = len(values)
            if count == 1:
                centers = [width / 2.0]
                slot = usable_width
            else:
                step = usable_width / (count + 1)
                centers = [margin_x + step * (index + 1) for index in range(count)]
                slot = step
            half_width = 27.0 if count == 1 else min(27.0, max(18.0, slot / 2.0 - 4.0))
            for value, x in zip(values, centers):
                positions[value] = (x, row_y[level])
                half_widths[value] = half_width

        self._last_positions = positions
        self._last_levels = levels
        self._last_content_height = content_height

        legend_y = y_offset + 14.0
        self.create_text(
            12,
            legend_y,
            anchor="nw",
            text="Уровни зависимостей сверху вниз · x → y: x ≺ y",
            fill=MUTED,
            font=(FONT, 8),
        )
        self.create_text(
            width - 12,
            legend_y,
            anchor="ne",
            text="№ — позиция в W · m — выбранный",
            fill=MUTED,
            font=(FONT, 8),
        )

        covers = self._covers(presentation)
        for source, target in covers:
            self._draw_edge(
                source,
                target,
                positions,
                half_widths,
                half_height,
                levels,
                n,
                width,
            )

        if not covers and n > 1:
            self.create_text(
                12,
                y_offset + 34,
                anchor="nw",
                text="Рёбер нет: все элементы несравнимы",
                fill=MUTED,
                font=(FONT, 8),
            )

        issued = {value: index + 1 for index, value in enumerate(presentation.result)}
        for value in range(1, n + 1):
            x, y = positions[value]
            half_width = half_widths[value]
            is_issued = value in issued
            is_current = presentation.w > 0 and value == presentation.m
            if is_current:
                self._rounded_rectangle(
                    x - half_width - 5,
                    y - half_height - 5,
                    x + half_width + 5,
                    y + half_height + 5,
                    15,
                    fill="",
                    outline="#D8E2FF",
                    width=5,
                )
            if is_current:
                fill = ACCENT_SOFT
                outline = ACCENT
                line_width = 3
            elif is_issued:
                fill = TEAL_SOFT
                outline = TEAL
                line_width = 2
            else:
                fill = "#F8FAFD"
                outline = LINE
                line_width = 1.2
            self._rounded_rectangle(
                x - half_width,
                y - half_height,
                x + half_width,
                y + half_height,
                12,
                fill=fill,
                outline=outline,
                width=line_width,
                tags=("vertex", f"vertex-{value}"),
            )
            font_size = 14 if half_width >= 23 else 12
            self.create_text(
                x,
                y,
                text=str(value),
                fill=INK,
                font=(FONT, font_size, "bold"),
                tags=("vertex", f"vertex-{value}"),
            )
            if is_issued:
                order = issued[value]
                badge_width = 30 if order < 10 else 38
                badge_top = y - half_height - 10
                badge_bottom = badge_top + 19
                badge_right = x + half_width
                badge_left = badge_right - badge_width
                badge_fill = ACCENT if is_current else TEAL
                self._rounded_rectangle(
                    badge_left,
                    badge_top,
                    badge_right,
                    badge_bottom,
                    7,
                    fill=badge_fill,
                    outline=SURFACE,
                    width=1.5,
                    tags=("order-badge", f"vertex-{value}"),
                )
                self.create_text(
                    (badge_left + badge_right) / 2.0,
                    (badge_top + badge_bottom) / 2.0 - 0.5,
                    text=f"№{order}",
                    fill="#FFFFFF",
                    font=(FONT, 8, "bold"),
                    tags=("order-badge", f"vertex-{value}"),
                )
            if is_current:
                self.create_text(
                    x - half_width + 2,
                    y - half_height - 8,
                    text="m",
                    fill=ACCENT,
                    font=(FONT, 9, "bold"),
                    tags=("vertex", f"vertex-{value}"),
                )

    def _draw_edge(
        self,
        source: int,
        target: int,
        positions: dict[int, tuple[float, float]],
        half_widths: dict[int, float],
        half_height: float,
        levels: dict[int, int],
        n: int,
        width: float,
    ) -> None:
        sx, sy = positions[source]
        tx, ty = positions[target]
        start = (sx, sy + half_height + 1.0)
        end = (tx, ty - half_height - 1.0)
        span = levels[target] - levels[source]

        if span <= 1:
            points = [start, end]
        else:
            intermediate = [
                value
                for value in range(1, n + 1)
                if levels[source] < levels[value] < levels[target]
            ]
            points = self._curved_edge(
                start,
                end,
                intermediate,
                positions,
                half_widths,
                half_height,
                width,
            )

        coords: list[float] = []
        for point in points:
            coords.extend((point[0], point[1]))
        # Светлая подложка отделяет стрелку от линий других рёбер.
        self.create_line(
            *coords,
            fill=EDGE_HALO,
            width=6,
            capstyle=tk.ROUND,
            joinstyle=tk.ROUND,
            tags=("edge",),
        )
        self.create_line(
            *coords,
            fill=EDGE,
            width=2.2,
            arrow=tk.LAST,
            arrowshape=(11, 13, 5),
            capstyle=tk.ROUND,
            joinstyle=tk.ROUND,
            tags=("edge",),
        )

    @staticmethod
    def _curved_edge(
        start: tuple[float, float],
        end: tuple[float, float],
        intermediate: list[int],
        positions: dict[int, tuple[float, float]],
        half_widths: dict[int, float],
        half_height: float,
        width: float,
    ) -> list[tuple[float, float]]:
        """Квадратичная кривая для ребра Хассе через несколько уровней."""

        middle_y = (start[1] + end[1]) / 2.0
        base_x = (start[0] + end[0]) / 2.0
        best_points: list[tuple[float, float]] | None = None
        best_score: int | None = None
        for offset in (0.0, 70.0, -70.0, 140.0, -140.0):
            control_x = min(width - 28.0, max(28.0, base_x + offset))
            points: list[tuple[float, float]] = []
            for step in range(17):
                t = step / 16.0
                one_minus = 1.0 - t
                x = (
                    one_minus * one_minus * start[0]
                    + 2.0 * one_minus * t * control_x
                    + t * t * end[0]
                )
                y = (
                    one_minus * one_minus * start[1]
                    + 2.0 * one_minus * t * middle_y
                    + t * t * end[1]
                )
                points.append((x, y))
            score = 0
            for value in intermediate:
                nx, ny = positions[value]
                safe_half_width = half_widths[value] + 10.0
                safe_half_height = half_height + 10.0
                if any(
                    abs(px - nx) < safe_half_width
                    and abs(py - ny) < safe_half_height
                    for px, py in points[2:-2]
                ):
                    score += 1
            if best_score is None or score < best_score:
                best_score = score
                best_points = points
            if score == 0:
                break
        return best_points if best_points is not None else [start, end]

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
            x0 + radius,
            y0,
            x1 - radius,
            y0,
            x1,
            y0,
            x1,
            y0 + radius,
            x1,
            y1 - radius,
            x1,
            y1,
            x1 - radius,
            y1,
            x0 + radius,
            y1,
            x0,
            y1,
            x0,
            y1 - radius,
            x0,
            y0 + radius,
            x0,
            y0,
        )
        return self.create_polygon(points, smooth=True, splinesteps=20, **options)


__all__ = ["TopologyGraph", "dependency_levels"]
