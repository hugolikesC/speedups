"""Exact controls for a stream of edits and requests. Python 3.10+, no dependencies."""
from __future__ import annotations


def direct(evaluate, initial, frames):
    """Each requested occurrence gets a call. None tombstones behave as a miss."""
    state = initial.copy()
    get = state.get
    for delta, requests in frames:
        state.update(delta)
        yield [evaluate(k, get) for k in requests]


def flush(evaluate, initial, frames):
    """Retain results until any visible value changes."""
    state = initial.copy()
    get = state.get
    answers = {}
    for delta, requests in frames:
        if delta and any(get(k) != v for k, v in delta.items()):
            state.update(delta)
            answers.clear()
        out = []
        for k in requests:
            if k not in answers:
                answers[k] = evaluate(k, get)
            out.append(answers[k])
        yield out


def validate(evaluate, initial, frames):
    """Retain the last answer and all its observed values per request."""
    state = initial.copy()
    get = state.get
    cache = {}

    def record(key):
        value = get(key)
        reads[key] = value
        return value

    for delta, requests in frames:
        state.update(delta)
        out = []
        for k in requests:
            if k in cache:
                result, reads = cache[k]
                for key, value in reads.items():
                    if get(key) != value:
                        break
                else:
                    out.append(result)
                    continue
            reads = {}
            result = evaluate(k, record)
            cache[k] = result, reads
            out.append(result)
        yield out


def indexed(evaluate, initial, frames):
    """Primary method. Remove results only when their own inputs change."""
    state = initial.copy()
    get = state.get
    answers = {}
    inputs = {}
    consumers = {}

    def record(key):
        reads.add(key)
        return get(key)

    for delta, requests in frames:
        # Visiting each effective change once is enough. Removing an entry
        # unlinks its other inputs before those inputs receive their edits.
        for key, value in delta.items():
            if get(key) == value:
                continue
            if value is None:
                del state[key]
            else:
                state[key] = value
            stale = consumers.pop(key, ())
            for k in stale:
                del answers[k]
                for other in inputs.pop(k):
                    if other != key:
                        users = consumers[other]
                        users.remove(k)
                        if not users:
                            del consumers[other]
        out = []
        for k in requests:
            if k not in answers:
                reads = set()
                answers[k] = evaluate(k, record)
                inputs[k] = reads
                for field in reads:
                    consumers.setdefault(field, set()).add(k)
            out.append(answers[k])
        yield out


CONTROLS = dict(direct=direct, flush=flush, validate=validate, indexed=indexed)
