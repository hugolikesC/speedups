"""Run equivalent resumable algorithms on one thread with explicit work shares."""
from __future__ import annotations

from collections.abc import Callable, Generator, Mapping
from contextlib import ExitStack
from dataclasses import dataclass
from inspect import GEN_CREATED, getgeneratorstate
from types import GeneratorType
from typing import Generic, TypeVar

T = TypeVar("T")


@dataclass(frozen=True)
class RaceResult(Generic[T]):
    """The first completed answer and exact numbers of next() calls."""

    winner: str
    value: T
    counts: tuple[tuple[str, int], ...]

    @property
    def total(self) -> int:
        return sum(count for _, count in self.counts)


class WorkLimitExceeded(RuntimeError):
    """The caller's next() budget was used before any candidate returned."""

    def __init__(self, counts: tuple[tuple[str, int], ...]):
        self.counts = counts
        super().__init__(f"no answer in {sum(n for _, n in counts)} steps")


def race(
    factories: Mapping[str, Callable[[], Generator[None, None, T]]],
    *,
    weights: Mapping[str, int] | None = None,
    quantum: int = 1,
    limit: int | None = None,
) -> RaceResult[T]:
    """Return the first answer from a cyclic schedule of Python generators.

    Each factory creates a fresh, independent generator. Yield after a bounded
    block of work and use return for the final result. A step is one next()
    call, including a final return. A candidate receives quantum * weight
    steps per round. Missing weights default to one. Factories start lazily
    in mapping order. All started generators are closed on every exit.

    The caller guarantees equivalent answers and safe early close. Exceptions
    abort the race. The optional step limit excludes setup and cleanup. Neither
    the weights nor the limit bound elapsed time or preempt a running step.
    """
    entries = tuple(factories.items())
    if not entries:
        raise ValueError("provide at least one candidate")
    if type(quantum) is not int or quantum < 1:
        raise ValueError("quantum must be a positive integer")
    if limit is not None and (type(limit) is not int or limit < 0):
        raise ValueError("limit must be a nonnegative integer or None")

    names = tuple(name for name, _ in entries)
    if any(type(name) is not str or not name for name in names):
        raise ValueError("candidate names must be nonempty strings")
    if len(set(names)) != len(names):
        raise ValueError("duplicate candidate name")
    if any(not callable(create) for _, create in entries):
        raise TypeError("each candidate must be a generator factory")
    shares = {} if weights is None else dict(weights)
    if shares.keys() - set(names):
        raise ValueError("weight for unknown candidate")
    if any(type(w) is not int or w <= 0 for w in shares.values()):
        raise ValueError("weights must be positive integers")
    allotments = tuple(quantum * shares.get(name, 1) for name in names)

    tasks: list[Generator[None, None, T] | None] = [None] * len(entries)
    counts = [0] * len(entries)
    left = limit
    with ExitStack() as cleanup:
        while True:
            for i, (name, create) in enumerate(entries):
                if left == 0:
                    raise WorkLimitExceeded(tuple(zip(names, counts)))
                task = tasks[i]
                if task is None:
                    task = create()
                    if type(task) is not GeneratorType:
                        raise TypeError(f"{name} did not create a Python generator")
                    if any(task is other for other in tasks):
                        raise ValueError("each candidate needs its own generator")
                    if getgeneratorstate(task) != GEN_CREATED:
                        raise ValueError("each factory must return a fresh generator")
                    cleanup.callback(task.close)
                    tasks[i] = task
                budget = allotments[i] if left is None else min(left, allotments[i])
                for step in range(1, budget + 1):
                    try:
                        next(task)
                    except StopIteration as answer:
                        counts[i] += step
                        return RaceResult(name, answer.value, tuple(zip(names, counts)))
                counts[i] += budget
                if left is not None:
                    left -= budget
