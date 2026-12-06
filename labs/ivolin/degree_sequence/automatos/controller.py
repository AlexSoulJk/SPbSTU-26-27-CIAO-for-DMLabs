"""Реальный CIAO Controller конструктивного критерия степенной последовательности."""
from __future__ import annotations
from dataclasses import dataclass, field
from ciao import (
    AutomatonContext, ControllerAutomaton, Emit, State,
    action, guard, provided_command, required_command, transition,
)
from ..contracts import DegreeSnapshot, Phase, RunMode, StartInput
from ..model import LinkedList, Node


@dataclass
class DegreeContext(AutomatonContext):
    """Локальная модель Havel–Hakimi: двусвязный список, рёбра и фаза."""
    original: tuple[int, ...] = ()
    mode: RunMode = RunMode.STEP
    phase: Phase = Phase.BOOT
    next_phase: Phase = Phase.BOOT
    lst: LinkedList = field(default_factory=LinkedList)
    edges: list[tuple[int, int]] = field(default_factory=list)
    postponed: list[int] = field(default_factory=list)
    chosen_id: int | None = None
    target: Node | None = None
    i: int = 0
    d: int = 0
    j: int = 0
    rounds: int = 0
    degree_sum: int = 0
    invalid_index: int | None = None
    verdict: str = "RUNNING"
    reason: str = ""
    controller_ticks: int = 0
    edges_created: int = 0
    completed_edges: int = 0
    message: str = ""
    finished: bool = False


class DegreeController(ControllerAutomaton[DegreeContext]):
    """CIAO-автомат проверки степеней и конструктивной редукции."""
    idle = State(initial=True)
    boot = State()
    validate = State()
    initial_sort = State()
    parity = State()
    choose = State()
    reduce = State()
    ordering = State()
    wait_view = State()
    paused = State()
    dispatch = State()
    completed = State()

    @provided_command
    def start(self, request: StartInput) -> None:
        """Принимает команду начала вычисления с исходными параметрами."""
        ...
    @provided_command
    def tick(self) -> None:
        """Принимает событие одного вычислительного перехода автомата."""
        ...
    @provided_command
    def resume(self) -> None:
        """Принимает внутреннее событие возобновления следующей вычислительной фазы."""
        ...
    @provided_command
    def next_step(self) -> None:
        """Принимает команду продолжить остановленный вычислительный автомат."""
        ...
    @provided_command
    def draw_completed(self) -> None:
        """Сообщает Controller, что View завершил показ кадра."""
        ...
    @required_command
    def draw(self, snapshot: DegreeSnapshot) -> None:
        """Принимает или передаёт снимок модели для визуализации."""
        ...
    @required_command
    def continue_run(self) -> None:
        """Планирует очередное вычислительное событие Controller.tick."""
        ...
    @required_command
    def continue_dispatch(self) -> None:
        """Запускает выбор следующей вычислительной фазы Controller."""
        ...
    @required_command
    def restart_ready(self) -> None:
        """Передаёт разрешение начать новый запуск после завершения."""
        ...
    @required_command
    def step_ready(self) -> None:
        """Передаёт разрешение выполнить следующий ручной шаг."""
        ...
    @guard(text="i < p")
    def has_degrees(self, ctx: DegreeContext) -> bool:
        """Проверяет, остались ли непроверенные исходные степени."""
        return ctx.i < len(ctx.original)

    @guard(text="i = p и степень некорректна")
    def invalid_end(self, ctx: DegreeContext) -> bool:
        """Выявляет недопустимую степень после проверки исходной последовательности."""
        return ctx.i >= len(ctx.original) and ctx.invalid_index is not None

    @guard(text="sum(D) mod 2 = 1")
    def odd_sum(self, ctx: DegreeContext) -> bool:
        """Определяет нарушение необходимого условия чётности суммы степеней."""
        return ctx.degree_sum % 2 == 1

    @guard(text="L пуста или max(L).degree = 0")
    def zero_tail(self, ctx: DegreeContext) -> bool:
        """Проверяет, не остались ли в списке только нулевые степени."""
        return ctx.lst.tail is None or ctx.lst.tail.degree == 0

    @guard(text="max(L).degree >= |L|")
    def oversized(self, ctx: DegreeContext) -> bool:
        """Проверяет, не превосходит ли выбранная степень число соседей."""
        return (ctx.lst.tail is not None and ctx.lst.tail.degree > 0 and
                ctx.lst.tail.degree >= ctx.lst.size)

    @guard(text="j = d")
    def all_processed(self, ctx: DegreeContext) -> bool:
        """Проверяет, уменьшены ли степени всех выбранных соседей."""
        return ctx.j == ctx.d

    @guard(text="j < d и (u = nil или u.degree <= 0)")
    def insufficient(self, ctx: DegreeContext) -> bool:
        """Проверяет, есть ли подходящий следующий сосед положительной степени."""
        return ctx.j < ctx.d and (ctx.target is None or ctx.target.degree <= 0)

    @guard(text="отрисовано последнее состояние")
    def finished(self, ctx: DegreeContext) -> bool:
        """Проверяет, завершился ли математический алгоритм."""
        return ctx.finished

    @guard(text="автоматически, ещё не завершено")
    def automatic(self, ctx: DegreeContext) -> bool:
        """Разрешает автопродолжение только до последнего кадра."""
        return not ctx.finished and ctx.mode is RunMode.AUTOMATIC

    @guard(text="next_phase = validate")
    def to_validate(self, ctx: DegreeContext) -> bool:
        """Разрешает переход к фазе validate согласно next_phase."""
        return ctx.next_phase is Phase.VALIDATE

    @guard(text="next_phase = initial_sort")
    def to_sort(self, ctx: DegreeContext) -> bool:
        """Разрешает переход к фазе sort согласно next_phase."""
        return ctx.next_phase is Phase.SORT

    @guard(text="next_phase = parity")
    def to_parity(self, ctx: DegreeContext) -> bool:
        """Разрешает переход к фазе parity согласно next_phase."""
        return ctx.next_phase is Phase.PARITY

    @guard(text="next_phase = choose")
    def to_choose(self, ctx: DegreeContext) -> bool:
        """Разрешает переход к фазе choose согласно next_phase."""
        return ctx.next_phase is Phase.CHOOSE

    @guard(text="next_phase = reduce")
    def to_reduce(self, ctx: DegreeContext) -> bool:
        """Разрешает переход к фазе reduce согласно next_phase."""
        return ctx.next_phase is Phase.REDUCE

    @guard(text="next_phase = ordering")
    def to_order(self, ctx: DegreeContext) -> bool:
        """Разрешает переход к фазе order согласно next_phase."""
        return ctx.next_phase is Phase.ORDERING

    @action
    def setup(self, ctx: DegreeContext, request: StartInput) -> None:
        """Проверяет параметры и инициализирует модель нового запуска."""
        if not request.degrees or len(request.degrees) > 30:
            raise ValueError("Число вершин должно быть от 1 до 30")
        if any(type(x) is not int for x in request.degrees):
            raise ValueError("Степени должны быть целыми")
        if not isinstance(request.mode, RunMode):
            raise ValueError("Некорректный режим запуска")
        ctx.original = request.degrees
        ctx.mode = request.mode
        ctx.phase = ctx.next_phase = Phase.BOOT
        ctx.lst = LinkedList()
        ctx.edges.clear()
        ctx.postponed.clear()
        ctx.chosen_id = ctx.target = None
        ctx.i = ctx.d = ctx.j = ctx.rounds = ctx.degree_sum = 0
        ctx.invalid_index = None
        ctx.verdict, ctx.reason, ctx.message = "RUNNING", "", ""
        ctx.controller_ticks = ctx.edges_created = ctx.completed_edges = 0
        ctx.finished = False

    @staticmethod
    def _begin(ctx: DegreeContext, phase: Phase) -> None:
        """Переводит математический Controller на следующую вычислительную фазу."""
        ctx.controller_ticks += 1
        ctx.phase = phase

    @staticmethod
    def _reject(ctx: DegreeContext, verdict: str, reason: str) -> None:
        """Фиксирует причину отказа и помечает алгоритм завершённым."""
        ctx.verdict = verdict
        ctx.reason = reason
        ctx.edges.clear()
        ctx.next_phase = Phase.FINISH
        ctx.finished = True

    @action
    def initialize(self, ctx: DegreeContext) -> None:
        """Создаёт начальное состояние вычисления и сбрасывает счётчики."""
        self._begin(ctx, Phase.BOOT)
        for vertex, degree in enumerate(ctx.original, 1):
            ctx.lst.append(Node(vertex, degree))
        ctx.next_phase = Phase.VALIDATE
        ctx.message = "Создан двусвязный список исходных степеней"

    @action
    def check_degree(self, ctx: DegreeContext) -> None:
        """Учитывает очередную проверку допустимости исходной степени."""
        self._begin(ctx, Phase.VALIDATE)
        value = ctx.original[ctx.i]
        ctx.i += 1
        if not 0 <= value < len(ctx.original):
            if ctx.invalid_index is None:
                ctx.invalid_index = ctx.i
            ctx.message = f"Недопустимая степень {value} у вершины {ctx.i}"
        else:
            ctx.degree_sum += value
            ctx.message = f"Проверена степень вершины {ctx.i}: {value}"
        ctx.next_phase = Phase.VALIDATE

    @action
    def reject_invalid(self, ctx: DegreeContext) -> None:
        """Помечает результат как ошибочный ввод по величине степени."""
        self._begin(ctx, Phase.VALIDATE)
        self._reject(ctx, "INVALID_INPUT", "INVALID_DEGREE")
        ctx.message = "Обнаружена некорректная исходная степень"

    @action
    def validate_done(self, ctx: DegreeContext) -> None:
        """Завершает проверку степеней и назначает сортировку."""
        self._begin(ctx, Phase.VALIDATE)
        ctx.next_phase = Phase.SORT
        ctx.message = "Все исходные степени проверены"

    @action
    def sort(self, ctx: DegreeContext) -> None:
        """Сортирует исходный список перед конструктивной редукцией."""
        self._begin(ctx, Phase.SORT)
        ctx.lst.initial_sort()
        ctx.next_phase = Phase.PARITY
        ctx.message = "Начальная сортировка списка L"

    @action
    def reject_odd(self, ctx: DegreeContext) -> None:
        """Завершает проверку отрицательным ответом при нечётной сумме."""
        self._begin(ctx, Phase.PARITY)
        self._reject(ctx, "NOT_GRAPHICAL", "ODD_SUM")
        ctx.message = "Нечётная сумма степеней"

    @action
    def parity_done(self, ctx: DegreeContext) -> None:
        """После чётной суммы разрешает перейти к выбору вершины."""
        self._begin(ctx, Phase.PARITY)
        ctx.next_phase = Phase.CHOOSE
        ctx.message = "Сумма степеней чётная"

    @action
    def accept(self, ctx: DegreeContext) -> None:
        """Фиксирует успех, когда положительных остаточных степеней нет."""
        self._begin(ctx, Phase.CHOOSE)
        ctx.verdict = "GRAPHICAL"
        ctx.next_phase = Phase.FINISH
        ctx.finished = True
        ctx.target = None
        ctx.message = "Все остаточные степени равны нулю; граф построен"

    @action
    def reject_oversized(self, ctx: DegreeContext) -> None:
        """Отказывает при невозможности выбрать достаточно соседей."""
        self._begin(ctx, Phase.CHOOSE)
        self._reject(ctx, "NOT_GRAPHICAL", "DEGREE_EXCEEDS_REMAINING")
        ctx.message = "Слишком высокая остаточная степень"

    @action
    def select(self, ctx: DegreeContext) -> None:
        """Удаляет вершину с максимальной степенью и начинает редукцию."""
        self._begin(ctx, Phase.CHOOSE)
        item = ctx.lst.pop_tail()
        ctx.chosen_id, ctx.d, ctx.j = item.vertex, item.degree, 0
        ctx.postponed.append(item.vertex)
        ctx.target = ctx.lst.tail
        ctx.next_phase = Phase.REDUCE
        ctx.message = f"Отложена вершина {item.vertex} степени {item.degree}"

    @action
    def reduce_done(self, ctx: DegreeContext) -> None:
        """После обработки соседей переводит Controller к Ordering."""
        self._begin(ctx, Phase.REDUCE)
        ctx.target = None
        ctx.next_phase = Phase.ORDERING
        ctx.message = "Соседи выбраны; требуется Ordering"

    @action
    def reject_insufficient(self, ctx: DegreeContext) -> None:
        """Отказывает при нехватке соседей с положительными степенями."""
        self._begin(ctx, Phase.REDUCE)
        self._reject(ctx, "NOT_GRAPHICAL", "INSUFFICIENT_POSITIVE_DEGREES")
        ctx.message = "Недостаточно положительных остаточных степеней"

    @action
    def add_edge(self, ctx: DegreeContext) -> None:
        """Уменьшает остаточную степень соседа и добавляет ребро."""
        self._begin(ctx, Phase.REDUCE)
        assert ctx.target is not None and ctx.chosen_id is not None
        node = ctx.target
        before = node.degree
        node.degree -= 1
        ctx.edges.append((ctx.chosen_id, node.vertex))
        ctx.edges_created += 1
        ctx.j += 1
        if ctx.j < ctx.d:
            ctx.target = node.left
        ctx.next_phase = Phase.REDUCE
        ctx.message = f"Ребро ({ctx.chosen_id}, {node.vertex}); {before} → {node.degree}"

    @action
    def apply_ordering(self, ctx: DegreeContext) -> None:
        """Восстанавливает порядок списка слиянием двух отсортированных частей."""
        self._begin(ctx, Phase.ORDERING)
        ctx.lst.ordering(ctx.d)
        ctx.rounds += 1
        ctx.completed_edges = ctx.edges_created
        ctx.target = None
        ctx.next_phase = Phase.CHOOSE
        ctx.message = "Ordering: слияние упорядоченного префикса и суффикса"

    @staticmethod
    def _snapshot(ctx: DegreeContext) -> DegreeSnapshot:
        """Копирует модель в неизменяемый снимок для передачи View."""
        nodes = tuple(ctx.lst)
        return DegreeSnapshot(
            original=ctx.original,
            remaining=tuple(node.key for node in nodes),
            links=tuple((node.vertex, node.left.vertex if node.left else None,
                         node.right.vertex if node.right else None) for node in nodes),
            edges=tuple(ctx.edges), postponed=tuple(ctx.postponed),
            chosen_id=ctx.chosen_id,
            target_id=ctx.target.vertex if ctx.target else None,
            phase=ctx.phase,
            i=ctx.i, d=ctx.d, j=ctx.j, rounds=ctx.rounds,
            degree_sum=ctx.degree_sum, invalid_index=ctx.invalid_index,
            verdict=ctx.verdict, reason=ctx.reason,
            controller_ticks=ctx.controller_ticks,
            edges_created=ctx.edges_created, completed_edges=ctx.completed_edges,
            message=ctx.message, finished=ctx.finished,
        )

    @action(emit=draw)
    def publish(self, ctx: DegreeContext, emit: Emit) -> None:
        """Создаёт снимок состояния и передаёт его в View."""
        emit(self._snapshot(ctx))

    @action(emit=continue_run)
    def schedule_next(self, ctx: DegreeContext, emit: Emit) -> None:
        """Планирует дальнейший вычислительный переход через CIAO Runtime."""
        emit()

    @action(emit=continue_dispatch)
    def schedule_dispatch(self, ctx: DegreeContext, emit: Emit) -> None:
        """Запускает выбор следующей фазы через отдельное событие."""
        emit()

    @action(emit=restart_ready)
    def notify_restart(self, ctx: DegreeContext, emit: Emit) -> None:
        """Сигнализирует окну о готовности нового запуска."""
        emit()

    @action(emit=step_ready)
    def notify_step(self, ctx: DegreeContext, emit: Emit) -> None:
        """Разрешает пользователю очередной ручной шаг."""
        emit()

    @action
    def fail_missing_phase(self, ctx: DegreeContext) -> None:
        """Завершает с ошибкой при невозможном значении следующей фазы."""
        raise RuntimeError(f"Необработанная следующая фаза {ctx.next_phase}")

    on_start = transition(source=idle, event=start, actions=(setup, schedule_next), target=boot)
    on_restart = transition(source=completed, event=start, actions=(setup, schedule_next), target=boot)

    on_boot = transition(source=boot, event=tick, actions=(initialize, publish), target=wait_view)
    on_check = transition(source=validate, event=tick, guard=has_degrees,
                          actions=(check_degree, publish), target=wait_view)
    on_invalid = transition(source=validate, event=tick, guard=invalid_end,
                            actions=(reject_invalid, publish), target=wait_view)
    on_validated = transition(source=validate, event=tick, otherwise=True,
                              actions=(validate_done, publish), target=wait_view)
    on_sort = transition(source=initial_sort, event=tick,
                         actions=(sort, publish), target=wait_view)
    on_odd = transition(source=parity, event=tick, guard=odd_sum,
                        actions=(reject_odd, publish), target=wait_view)
    on_even = transition(source=parity, event=tick, otherwise=True,
                         actions=(parity_done, publish), target=wait_view)
    on_success = transition(source=choose, event=tick, guard=zero_tail,
                            actions=(accept, publish), target=wait_view)
    on_oversized = transition(source=choose, event=tick, guard=oversized,
                              actions=(reject_oversized, publish), target=wait_view)
    on_choose = transition(source=choose, event=tick, otherwise=True,
                           actions=(select, publish), target=wait_view)
    on_reduce_done = transition(source=reduce, event=tick, guard=all_processed,
                                actions=(reduce_done, publish), target=wait_view)
    on_reduction_fail = transition(source=reduce, event=tick, guard=insufficient,
                                   actions=(reject_insufficient, publish), target=wait_view)
    on_add = transition(source=reduce, event=tick, otherwise=True,
                        actions=(add_edge, publish), target=wait_view)
    on_ordering = transition(source=ordering, event=tick,
                             actions=(apply_ordering, publish), target=wait_view)

    on_final_ack = transition(source=wait_view, event=draw_completed, guard=finished,
                              actions=(notify_restart,), target=completed)
    on_auto_ack = transition(source=wait_view, event=draw_completed, guard=automatic,
                             actions=(schedule_dispatch,), target=dispatch)
    on_manual_ack = transition(source=wait_view, event=draw_completed, otherwise=True,
                               actions=(notify_step,), target=paused)
    on_next = transition(source=paused, event=next_step,
                         actions=(schedule_dispatch,), target=dispatch)

    on_dispatch_validate = transition(source=dispatch, event=resume, guard=to_validate,
                                      actions=(schedule_next,), target=validate)
    on_dispatch_sort = transition(source=dispatch, event=resume, guard=to_sort,
                                  actions=(schedule_next,), target=initial_sort)
    on_dispatch_parity = transition(source=dispatch, event=resume, guard=to_parity,
                                    actions=(schedule_next,), target=parity)
    on_dispatch_choose = transition(source=dispatch, event=resume, guard=to_choose,
                                    actions=(schedule_next,), target=choose)
    on_dispatch_reduce = transition(source=dispatch, event=resume, guard=to_reduce,
                                    actions=(schedule_next,), target=reduce)
    on_dispatch_order = transition(source=dispatch, event=resume, guard=to_order,
                                   actions=(schedule_next,), target=ordering)
    on_dispatch_impossible = transition(source=dispatch, event=resume, otherwise=True,
                                        actions=(fail_missing_phase,), target=completed)


__all__ = ["DegreeContext", "DegreeController"]
