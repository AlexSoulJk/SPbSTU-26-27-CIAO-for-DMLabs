from dataclasses import dataclass, field

MODES = {"Прямой": "preorder", "Симметричный": "inorder", "Обратный": "postorder"}


def parse_nodes(text: str) -> tuple[int | None, ...]:
    tokens = text.replace(",", " ").split()
    values = []
    for position, token in enumerate(tokens, start=1):
        if token.lower() in {"-", "null", "none", "#"}:
            values.append(None)
            continue
        try:
            values.append(int(token))
        except ValueError as error:
            raise ValueError(
                f"Позиция {position}: ожидается целое число или символ '-'"
            ) from error
    nodes = tuple(values)
    if len(nodes) > 63:
        raise ValueError("Не более 63 позиций (6 уровней)")
    for i, value in enumerate(nodes):
        if i and value is not None and nodes[(i-1)//2] is None:
            raise ValueError(f"У позиции {i+1} отсутствует родитель")
    return nodes


@dataclass
class Traversal:
    nodes: tuple[int | None, ...] = ()
    mode: str = "inorder"
    p: int | None = None
    q: int | None = None
    stack: list[int] = field(default_factory=list)
    visited: list[int] = field(default_factory=list)
    active: int | None = None
    message: str = ""

    @classmethod
    def begin(cls, nodes, mode):
        return cls(nodes, mode, 0 if nodes and nodes[0] is not None else None,
                   message="Начало обхода: стек пуст")

    def child(self, index: int, right: bool = False) -> int | None:
        i = 2*index + (2 if right else 1)
        return i if i < len(self.nodes) and self.nodes[i] is not None else None

    def done(self) -> bool:
        return self.p is None and not self.stack

    def needs_right(self) -> bool:
        if self.mode != "postorder" or self.p is not None or not self.stack:
            return False
        r = self.child(self.stack[-1], True)
        return r is not None and r != self.q

    def push(self):
        assert self.p is not None
        u = self.p
        self.active = u
        self.stack.append(u)
        if self.mode == "preorder":
            self.visited.append(u)
        self.p = self.child(u)
        self.message = f"Узел {self.nodes[u]}: в стек, переход влево"
        if self.mode == "preorder":
            self.message += ", выдача значения"

    def go_right(self):
        u = self.stack[-1]
        self.p = self.child(u, True)
        self.active = self.p
        self.message = f"Переход в правое поддерево узла {self.nodes[u]}"

    def pop(self):
        u = self.stack.pop()
        self.active = u
        if self.mode == "postorder":
            self.q = u
            self.visited.append(u)
            self.message = f"Извлечён узел {self.nodes[u]}: выдача значения"
        else:
            if self.mode == "inorder":
                self.visited.append(u)
            self.p = self.child(u, True)
            self.message = f"Извлечён узел {self.nodes[u]}: переход вправо"
            if self.mode == "inorder":
                self.message += ", выдача значения"
