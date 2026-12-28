"""Reuse results across complete edits to a finite collection of inputs."""
from __future__ import annotations

import sys
from collections.abc import Callable, Iterable, Iterator
from typing import TypeVar

T = TypeVar("T")
Value = int | str | bytes
Read = Callable[[str], Value | None]
Frame = tuple[dict[str, Value | None], list[str]]


def _matches(trace, state):
    # With -b or -bb a bytes/str or bytes/int comparison can warn or raise.
    # The fast dict view operation can make those comparisons internally.
    for key, saved in trace.items():
        current = state[key]
        if type(saved) is not type(current) or saved != current:
            return False
    return True


def map_edits(
    evaluate: Callable[[str, Read], T],
    initial: dict[str, Value],
    frames: Iterable[Frame],
) -> Iterator[list[T]]:
    """Yield a new list of answers for each (edits, requests) frame.

    Use plain dicts, lists, str identifiers, and int (excluding bool), str
    or bytes values. None in edits deletes a key. A missing read returns
    None. Provide all edits in order and do not mutate a frame until its
    output has been yielded. The initial copy is made on first iteration.

    evaluate(request, read) must be pure and deterministic. All varying
    inputs must come from read(key) during the call. Results must be safe to
    share, including across frames. These preconditions are not checked.

    Retains all distinct requests and all field names, including missing
    ones, for the duration of the stream. See docs/validated.md for limits.
    """
    state = initial.copy()
    present = state.items()
    # Absent fields also need a pair in present for subset validation.
    lookup = state.setdefault
    cache = {}
    hit = cache.get
    prior = layout = None
    strict = sys.flags.bytes_warning

    def read(key):
        value = lookup(key)
        trace[key] = value
        return value

    for delta, requests in frames:
        state.update(delta)
        out = []
        if prior == requests:
            # All slots were valid after the last frame. Duplicates share a
            # mutable entry [answer, live items view, trace dict, request].
            if layout is None:
                layout = [cache[q] for q in requests]
            if not delta:
                yield [entry[0] for entry in layout]
                continue
            if len(delta) == 1:
                key = next(iter(delta))
                current = delta[key]
                for entry in layout:
                    trace = entry[2]
                    if key in trace and (
                        type(trace[key]) is not type(current) or trace[key] != current
                    ):
                        trace.clear()
                        entry[0] = evaluate(entry[3], read)
                    out.append(entry[0])
                yield out
                continue
            for entry in layout:
                valid = _matches(entry[2], state) if strict else entry[1] <= present
                if not valid:
                    trace = entry[2]
                    trace.clear()
                    entry[0] = evaluate(entry[3], read)
                out.append(entry[0])
        else:
            # A returning request may have missed several whole frames.
            prior, layout = requests.copy(), None
            for q in requests:
                entry = hit(q)
                if entry is None:
                    trace = {}
                    value = evaluate(q, read)
                    cache[q] = [value, trace.items(), trace, q]
                elif (_matches(entry[2], state) if strict else entry[1] <= present):
                    value = entry[0]
                else:
                    trace = entry[2]
                    trace.clear()
                    value = entry[0] = evaluate(q, read)
                out.append(value)
        yield out
