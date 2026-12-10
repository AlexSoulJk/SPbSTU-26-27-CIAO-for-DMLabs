from dataclasses import dataclass
from ciao import (AutomatonContext, ControllerAutomaton, State, Emit, action, guard,
                  provided_command, required_command, transition)
from ..contracts import Frame, Input, Closure


@dataclass
class Work(AutomatonContext):
    task: Closure | None = None


class ClosureController(ControllerAutomaton[Work]):
    ready = State(initial=True)
    for_i = State()
    for_j = State()
    for_k = State()
    waiting = State()
    complete = State()

    @provided_command
    def load(self, entry: Input) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @required_command
    def request_tick(self) -> None: ...

    @required_command
    def output(self, frame: Frame) -> None: ...

    @action
    def install(self, ctx: Work, entry: Input) -> None:
        ctx.task = entry.task

    @guard
    def pivot_available(self, ctx: Work) -> bool:
        return ctx.task.pivot < len(ctx.task.masks)

    @guard
    def row_available(self, ctx: Work) -> bool:
        return ctx.task.row < len(ctx.task.masks)

    @guard
    def column_available(self, ctx: Work) -> bool:
        return ctx.task.col < len(ctx.task.masks)

    @action(emit=request_tick)
    def schedule(self, ctx: Work, emit: Emit) -> None:
        emit()

    @action
    def reset_row(self, ctx: Work) -> None:
        ctx.task.row = 0

    @action
    def reset_column(self, ctx: Work) -> None:
        ctx.task.col = 0

    @action
    def advance_pivot(self, ctx: Work) -> None:
        ctx.task.pivot += 1

    @action
    def advance_row(self, ctx: Work) -> None:
        ctx.task.row += 1

    @action(emit=output)
    def preview(self, ctx: Work, emit: Emit) -> None:
        emit(ctx.task.picture('Исходное отношение.'))

    @action(emit=output)
    def update_cell(self, ctx: Work, emit: Emit) -> None:
        matrix = ctx.task
        i, j, k = matrix.pivot, matrix.row, matrix.col
        bit = 1 << k
        previous = matrix.masks[j]
        if previous & (1 << i):
            matrix.masks[j] |= matrix.masks[i] & bit
        changed = previous != matrix.masks[j]
        note = f'Через {i+1}: T[{j+1}, {k+1}] — ' + (
            'найден новый путь' if changed else 'без изменения'
        )
        emit(matrix.picture(note, ((j, k),) if changed else (),
                            active=(j, k), pivot=i))
        matrix.col += 1

    @action(emit=output)
    def finish(self, ctx: Work, emit: Emit) -> None:
        emit(ctx.task.picture('Готово. Матрица транзитивного замыкания.', done=True))

    begin = transition(source=ready, event=load, actions=(install, preview), target=for_i)
    restart = transition(source=complete, event=load, actions=(install, preview), target=for_i)
    first_step = transition(source=for_i, event=ret_comp, actions=(schedule,), target=for_i)

    pivot_loop = transition(source=for_i, event=tick, guard=pivot_available,
                            actions=(reset_row, schedule), target=for_j)
    stop = transition(source=for_i, event=tick, otherwise=True,
                      actions=(finish,), target=complete)
    row_loop = transition(source=for_j, event=tick, guard=row_available,
                          actions=(reset_column, schedule), target=for_k)
    next_pivot = transition(source=for_j, event=tick, otherwise=True,
                            actions=(advance_pivot, schedule), target=for_i)
    cell_loop = transition(source=for_k, event=tick, guard=column_available,
                           actions=(update_cell,), target=waiting)
    next_row = transition(source=for_k, event=tick, otherwise=True,
                          actions=(advance_row, schedule), target=for_j)
    resume = transition(source=waiting, event=ret_comp,
                        actions=(schedule,), target=for_k)
