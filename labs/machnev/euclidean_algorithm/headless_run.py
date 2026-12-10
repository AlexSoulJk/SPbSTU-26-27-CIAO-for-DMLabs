"""Консольная демонстрация того же CIAO Program."""
import argparse
from .contracts import StartInput
from .session import LabSession


def main() -> None:
    parser = argparse.ArgumentParser(description="Алгоритм Евклида через CIAO")
    parser.add_argument("a", type=int, nargs="?", default=252)
    parser.add_argument("b", type=int, nargs="?", default=105)
    args = parser.parse_args()
    try:
        request = StartInput(args.a, args.b)
    except ValueError as exc:
        parser.error(str(exc))
    session = LabSession()
    session.start(request)
    while session.presentation.can_step:
        row = session.step().data.history[-1]
        print(f"{row.number}: {row.a} = {row.quotient} * {row.b} + {row.remainder}")
    print(session.presentation.status)
    print(f"tick: {session.presentation.data.tick_count}")
    for event in session.runtime.trace:
        print(f"{event.step_number}: {event.object_name}.{event.operation}: "
              f"{event.source_state} -> {event.target_state}")


if __name__ == "__main__":
    main()
