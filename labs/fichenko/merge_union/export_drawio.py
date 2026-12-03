"""Экспортирует программу слияния в редактируемую диаграмму draw.io."""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao.visualization.drawio import export_program_drawio

from labs.fichenko.merge_union import build_sample


def main() -> None:
    path = export_program_drawio(
        build_sample().program,
        Path(__file__).with_name("merge_union_program.drawio"),
    )
    print(f"Диаграмма сохранена: {path}")


if __name__ == "__main__":
    main()
