"""Independent event-by-event replay and interface checks for trial.py."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path


def _require(test):
    if not test:
        raise AssertionError("trial check failed")


def _plain(x, depth=0):
    if type(x) is tuple:
        return depth < 12 and all(_plain(y, depth + 1) for y in x)
    if type(x) is int:
        return x.bit_length() <= 256
    if type(x) is str:
        return x.isascii()
    return type(x) in (bytes, bool, type(None))


def _oracle(payload):
    kind, limit, schedule, requests = payload
    answers = []
    for state, count, total in requests:
        stream = []
        for x in schedule * count:
            if kind == "layout":
                free = limit - state
                if free < x:
                    stream.append(state)
                    total += free * free
                    state = 0
                state += x
            elif kind == "dither":
                bit, state = divmod(state + x, limit)
                stream.append(bit)
                total += bit
            elif kind == "dispatch":
                distance = next(d for d in range(limit)
                                if (x >> ((state + d) % limit)) & 1)
                who = (state + distance) % limit
                stream.append(who)
                total += distance
                state = (who + 1) % limit
            else:
                raw = state + x
                state = min(limit, max(0, raw))
                if raw != state:
                    stream.extend((int(raw > limit), abs(raw - state)))
                total += max(0, -raw)
        answers.append((state, total, bytes(stream)))
    return tuple(answers)


def _check_answer(actual, expected):
    _require(type(actual) is tuple and actual == expected and _plain(actual))
    _require(all(tuple(map(type, row)) == (int, int, bytes) for row in actual))
    _require(len(repr(actual)) < 1 << 20)


def _extra():
    yield "layout", 12, (2,), ((6, 18, 0), (2, 11, 0), (10, 8, 0))
    for kind, limit, schedule in (
        ("layout", 9, (4, 5, 9, 1)), ("layout", 83, (1, 1)),
        ("dither", 1, (0,)), ("dither", 16, (2, 6, 1, 7)),
        ("dispatch", 7, (1, 64, 33)), ("dispatch", 1, (1,)),
        ("inventory", 6, (-11, 3, 9, -1)), ("inventory", 255, (3, -2)),
        ("inventory", 6, (1, -1)), ("inventory", 20, (0,)),
    ):
        high = limit - 1 if kind in ("dispatch", "dither") else limit
        queries = tuple((s, n, 17 - n) for s in (high, 0, high // 2)
                        for n in (0, 1, 7, 8, 9, 65, 31, 32, 33, 129, 8))
        yield kind, limit, schedule, queries
        yield kind, limit, schedule, ()
    for period in (2, 3, 8, 15, 16, 31, 32, 33):
        queries = tuple((s, n, s - n) for s in reversed(range(period))
                        for n in (97, period - 1, period, period + 1, 99))
        yield "dither", period, (1,), queries
        yield "dispatch", period, ((1 << period) - 1,), queries


def check():
    spec = spec_from_file_location("trial_by_path", Path(__file__).with_name("trial.py"))
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    labels = trial.label()
    _require(type(labels) is tuple and len(set(labels)) == len(labels) == 4)
    _require(all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels))
    jobs = []
    for seed in (1, 2):
        cases = trial.cases(seed)
        _require(type(cases) is dict and tuple(cases) == ("first", "second", "third", "adverse"))
        _require(cases == trial.cases(seed))
        jobs.extend(cases.values())
    _require(all(a != b for a, b in zip(jobs[:4], jobs[4:])))
    jobs.extend(_extra())
    saved = []
    for payload in jobs:
        before = repr(payload)
        _require(_plain(payload) and len(before) < 1 << 20)
        expected = _oracle(payload)
        for solve in (trial.optimized, trial.direct, trial.strong):
            actual = solve(payload)
            _check_answer(actual, expected)
            _require(repr(payload) == before)
            saved.append((actual, expected))
    for actual, expected in saved:
        _check_answer(actual, expected)
    print("ok", len(jobs), "jobs,", sum(len(job[3]) for job in jobs), "queries per method")


if __name__ == "__main__":
    check()
