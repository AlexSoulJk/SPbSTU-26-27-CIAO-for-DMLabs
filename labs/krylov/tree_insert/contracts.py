from dataclasses import dataclass


@dataclass(frozen=True)
class Frame:
    rows: tuple
    note: str
    marks: tuple = ()
    done: bool = False


@dataclass
class Insertion:
    # Путь от корня кодируется строкой из L и R. Пустая строка — корень.
    nodes: dict
    key: int
    path: str = ''

    def picture(self, note, done=False):
        return Frame(tuple(self.nodes.items()), note, (self.path,), done)

    def descend(self, side):
        node = self.nodes[self.path]
        direction = 'влево' if side == 'L' else 'вправо'
        frame = self.picture(f'Сравниваем {self.key} и {node}. Переход {direction}.')
        self.path += side
        return frame


@dataclass(frozen=True)
class Input:
    task: Insertion
    automatic: bool = False
