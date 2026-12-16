"""Проверочный запуск той же CIAO-программы без Tkinter."""

from __future__ import annotations
from dataclasses import dataclass
from ciao import Runtime, TraceEvent
from .automatos import TreeView
from .contracts import StartRequest, Tree, TreeFrame
from .program import build_sample
from .tree import EXAMPLE_KEY, EXAMPLE_KEYS, build_tree, inorder, parse_key, parse_keys


@dataclass(frozen=True, slots=True)
class InsertResult:
    tree: Tree
    frames: tuple[TreeFrame, ...]
    trace: tuple[TraceEvent, ...]


def run_insert(tree: Tree, key: int) -> InsertResult:
    """Выполняет вставку автоматически через те же автоматы и соединения, что и GUI."""

    sample = build_sample()
    runtime = Runtime(sample.program)
    runtime.send(
        sample.view,
        TreeView.start_clicked,
        StartRequest(tree=tree, key=key, automatic=True),
    )
    runtime.run(max_steps=None)

    view_context = runtime.snapshot(sample.view).context
    if view_context.latest is None or not view_context.latest.done:
        raise RuntimeError("Расчёт не завершился: проверьте переходы автоматов.")

    return InsertResult(
        tree=view_context.latest.tree,
        frames=tuple(view_context.history),
        trace=tuple(runtime.trace),
    )


def main() -> None:
    initial_tree = build_tree(parse_keys(EXAMPLE_KEYS))
    key = parse_key(EXAMPLE_KEY)
    result = run_insert(initial_tree, key)

    print(f"Исходные ключи: {inorder(initial_tree)}")
    print(f"Вставляемый ключ: {key}")
    print("Ход выполнения:")
    for number, frame in enumerate(result.frames, start=1):
        print(f"  {number:02d}. {frame.message}")
    print(f"Результат (inorder): {inorder(result.tree)}")
    print(f"Снимков View: {len(result.frames)}")


if __name__ == "__main__":
    main()
