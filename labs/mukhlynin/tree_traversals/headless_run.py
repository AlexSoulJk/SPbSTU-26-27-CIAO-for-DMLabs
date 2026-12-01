"""Проверка трёх обходов без Tkinter."""

from ciao import Runtime

from .automatos.view import TraversalView
from .contracts import Node, StartInput, TraversalMode
from .program import build_program


def main() -> None:
    root = Node(1, Node(2, Node(4), Node(5)), Node(3, None, Node(6)))
    for mode in TraversalMode:
        sample = build_program()
        runtime = Runtime(sample.program)
        runtime.send(sample.view, TraversalView.start_clicked, StartInput(root, mode))
        runtime.run()
        while runtime.snapshot(sample.view).context.can_continue:
            runtime.send(sample.view, TraversalView.next_clicked)
            runtime.run()
        print(f"{mode.value}: {list(runtime.snapshot(sample.view).context.output)}")


if __name__ == "__main__":
    main()
