"""Bounded reuse of pure results across one-pass batches of string keys."""
from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from itertools import islice
from typing import TypeVar, cast

T = TypeVar("T")


def map_batches(
    evaluate: Callable[[str], T],
    batches: Iterable[list[str]],
    max_entries: int,
) -> Iterator[list[T]]:
    """Map a pure function over lists, deferring eviction until each list ends.

    Keep the last max_entries distinct IDs between batches, ordered by the
    most recent request. Within a batch evaluate each initially absent ID
    only once, at its first occurrence. The temporary dictionary may contain
    all distinct IDs in this batch plus the incoming cache.

    Supply plain lists of plain strings and a positive integer capacity.
    An ID must determine the same result for the entire stream. Results
    must be safe to share. Inputs may be reused after the corresponding
    fresh output list is yielded. Validation starts on first iteration.
    """
    if type(max_entries) is not int:
        raise TypeError("max_entries must be a plain integer")
    if max_entries < 1:
        raise ValueError("max_entries must be positive")
    if not callable(evaluate):
        raise TypeError("evaluate must be callable")

    cache: dict[str, T] = {}
    absent = cast(T, object())  # Private sentinel, never exposed to callers.

    def serve(batch: list[str]) -> list[T]:
        nonlocal cache
        if type(batch) is not list:
            raise TypeError("each batch must be a plain list")
        out = []
        for key in batch:
            if type(key) is not str:
                raise TypeError("each request must be a plain string")
            # Remove then reinsert on hits to record the last occurrence.
            value = cache.pop(key, absent)
            if value is absent:
                try:
                    value = evaluate(key)
                except StopIteration as exc:
                    # map() would treat this as normal end of input.
                    raise RuntimeError("evaluate raised StopIteration") from exc
            cache[key] = value
            out.append(value)
        if len(cache) > max_entries:
            recent = list(islice(reversed(cache), max_entries))
            cache = {key: cache[key] for key in reversed(recent)}
        return out

    # No local in the suspended generator retains the caller's previous row.
    yield from map(serve, batches)
