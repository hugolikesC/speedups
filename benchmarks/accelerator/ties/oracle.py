"""Untimed qualification for stable primary and secondary key ranking.

The specification orders input positions. Instrumented callbacks look up
keys by row identity. For an aliased object, occurrences are indistinguishable
to a callback, so its observable budget is the number of such occurrences.
"""

from collections import Counter
from itertools import product


class _Opaque:
    __slots__ = ()
    __hash__ = None

    def _reject(self, *args):
        raise AssertionError("the method inspected or compared a payload")

    __eq__ = __ne__ = __lt__ = __gt__ = __le__ = __ge__ = __bool__ = _reject


def _examples():
    # All pairs of two binary fields, in every sequence up to length four.
    pairs = tuple(product((-2, -1), (0, 1)))
    for n in range(5):
        rows = tuple(_Opaque() for _ in range(n))
        for i, keys in enumerate(product(pairs, repeat=n)):
            yield f"binary/{n}/{i}", rows, keys, range(n + 1)

    # Every list compares equal. Distinct objects may return different keys.
    a, b, c, d = [7], [7], [7], [7]
    rows = (a, b, a, c, d, d, c, b)
    keys = ((3, 1), (3, 0), (3, 1), (2, 4), (2, 4), (2, 4), (2, 4), (3, 0))
    yield "aliases", rows, keys, range(10)
    rows = (None, False, 0, (), "", b"", {}, [], None)
    keys = tuple((i % 2, 8 - i) for i in range(8)) + ((0, 8),)
    yield "false-valued", rows, keys, range(11)

    huge = 1 << 4096
    domains = (
        (huge, -huge, -1, -2, 0, 1 << 63, -huge - 1, huge + 1),
        ("", "\x00", "e\u0301", "\xe9", "\ud800", "\U0001f680", "x"*256, "x"*256 + "z"),
        (b"", b"\0", b"\xff", b"\xff\0", b"x"*256, b"\x80", b"\x7f", b"x"*256 + b"z"),
    )
    for first, second in product(domains, repeat=2):
        label = f"{type(first[0]).__name__}/{type(second[0]).__name__}"
        keys = tuple((first[i % 8], second[(19 * i // 8 + i) % 8]) for i in range(83))
        yield label, tuple({} for _ in keys), keys, (0, 1, 9, 10, 11, 12, 20, 41, 82, 83, 84)

    # Cross sizes used by common insertion, heap and run-based shortcuts.
    for n in (15, 16, 17, 31, 32, 33, 63, 64, 65, 127, 128, 129, 257, 1025, 4096):
        rows = tuple(_Opaque() for _ in range(n))
        patterns = (
            ("unique", lambda i: n - i),
            ("tied", lambda i: 0),
            ("runs", lambda i: i // 7),
            ("mixed", lambda i: (i * 47 + 5) % 17 if i % 5 else n + i),
        )
        for label, primary in patterns:
            if n > 1024 and label != "mixed":
                continue
            keys = tuple((primary(i), (i * 29) % 11) for i in range(n))
            yield f"{label}/{n}", rows, keys, (0, 1, 6, 7, 8, n // 2, n - 1, n, n + 1)


def _exercise(rank, strict, totals, label, rows, keys, limits):
    # Include the original input position explicitly as the final tie-breaker.
    order = sorted(range(len(rows)), key=lambda i: (*keys[i], i))
    lookup = {id(row): key for row, key in zip(rows, keys)}
    budget = Counter(map(id, rows))
    size = Counter(key[0] for key in keys)
    payloads = [(r, r.copy()) for r in rows if type(r) in (dict, list)]
    calls = {}

    def read(row, field):
        ref = id(row)
        if ref not in calls:
            raise AssertionError("callback received a foreign object")
        calls[ref][field] += 1
        return lookup[ref][field]

    def primary(row):
        return read(row, 0)

    def secondary(row):
        return read(row, 1)

    tests = [(k, "positional") for k in limits]
    tests.extend(((None, "default"), (None, "positional"), (10**100, "positional")))
    if strict:
        tests.append((len(rows) // 2, "keyword"))
    for limit, mode in tests:
        calls = {ref: [0, 0] for ref in budget}
        name = f"{label} {mode} limit={limit}"
        try:
            if mode == "default":
                result = rank(rows, primary, secondary)
            elif mode == "keyword":
                result = rank(rows=rows, primary=primary, secondary=secondary, limit=limit)
            else:
                result = rank(rows, primary, secondary, limit)
        except Exception as e:
            raise AssertionError(f"{name} raised {type(e).__name__} {str(e)[:180]}") from e

        selected = order[:limit]
        if type(result) is not tuple or len(result) != len(selected):
            raise AssertionError(f"{name} expected a plain tuple of length {len(selected)}")
        for position, i in enumerate(selected):
            if result[position] is not rows[i]:
                raise AssertionError(f"{name} output {position} must be input object {i}")
        if any(row != old for row, old in payloads):
            raise AssertionError(f"{name} changed an input payload")

        front = {keys[i][0] for i in selected}
        for ref, (a, b) in calls.items():
            count = budget[ref]
            key = lookup[ref][0]
            required = count if size[key] > 1 and key in front else 0
            if max(a, b) > count:
                raise AssertionError(f"{name} calls {(a, b)} exceeded {count} occurrences")
            if (limit == 0 or (strict and len(rows) <= 1)) and (a or b):
                raise AssertionError(f"{name} expected no callbacks")
            if strict and b != required:
                raise AssertionError(f"{name} expected {required} secondary calls, got {b}")
            totals["primary_calls"] += a
            totals["secondary_calls"] += b
            totals["tied_rows"] += required
        totals["cases"] += 1
        totals["rows"] += len(rows)
        totals["outputs"] += len(selected)


def _invalid(rank):
    class Integer(int):
        pass

    class Rows(tuple):
        pass

    def key(row):
        return 0

    rows = (0, 1)
    tests = [
        ("list", (list(rows), key, key), TypeError),
        ("tuple subclass", (Rows(rows), key, key), TypeError),
        ("primary", (rows, None, key), TypeError),
        ("secondary", (rows, key, 1), TypeError),
    ]
    for value in (True, False, 1.0, "1", Integer(2), object()):
        tests.append((f"limit type {type(value).__name__}", (rows, key, key, value), TypeError))
    for value in (-1, -(10**100)):
        tests.append(("negative limit", (rows, key, key, value), ValueError))
    for name, args, expected in tests:
        try:
            rank(*args)
        except expected:
            continue
        except Exception as e:
            raise AssertionError(f"{name} expected {expected.__name__}, got {type(e).__name__}") from e
        raise AssertionError(f"{name} should raise {expected.__name__}")
    return len(tests)


def qualify(rank, *, strict=False):
    """Check the valid input contract, optionally including the public wrapper."""
    totals = dict(cases=0, rows=0, outputs=0, primary_calls=0, secondary_calls=0,
                  tied_rows=0, invalid_cases=0)
    for label, rows, keys, limits in _examples():
        _exercise(rank, strict, totals, label, rows, keys, limits)
    if strict:
        totals["invalid_cases"] = _invalid(rank)
    return totals


def self_test():
    """Accept eager and selective controls and reject deliberately faulty ones."""
    def eager(rows, primary, secondary, limit=None):
        if limit == 0:
            return ()
        return tuple(sorted(rows, key=lambda r: (primary(r), secondary(r)))[:limit])

    def selective(rows, primary, secondary, limit=None):
        if type(rows) is not tuple or not callable(primary) or not callable(secondary):
            raise TypeError
        if limit is None:
            limit = len(rows)
        if type(limit) is not int:
            raise TypeError
        if limit < 0:
            raise ValueError
        if not limit or len(rows) <= 1:
            return rows[:limit]
        groups = {}
        for row in rows:
            groups.setdefault(primary(row), []).append(row)
        out = []
        for key in sorted(groups):
            group = groups[key]
            if len(group) > 1:
                group.sort(key=secondary)
            out.extend(group)
            if len(out) >= limit:
                break
        return tuple(out[:limit])

    def repeat(rows, primary, secondary, limit=None):
        if rows and limit != 0:
            primary(rows[0])
        return eager(rows, primary, secondary, limit)

    def wrong_start(rows, primary, secondary, limit=None):
        return eager(rows[:limit], primary, secondary, limit)

    def reversed_ties(rows, primary, secondary, limit=None):
        return eager(rows[::-1], primary, secondary, limit)

    def all_labels(rows, primary, secondary, limit=None):
        if len(rows) <= 1:
            return rows[:limit]
        return eager(rows, primary, secondary, limit)

    counts = {"eager": qualify(eager), "selective": qualify(selective, strict=True)}
    for check, expected in (
        (lambda: qualify(repeat), "exceeded"),
        (lambda: qualify(wrong_start), "input object"),
        (lambda: qualify(reversed_ties), "input object"),
        (lambda: qualify(eager, strict=True), "no callbacks"),
        (lambda: qualify(all_labels, strict=True), "secondary calls"),
        (lambda: _invalid(eager), "should raise"),
    ):
        try:
            check()
        except AssertionError as exc:
            if expected not in str(exc):
                raise
        else:
            raise AssertionError(f"undetected fault for {expected}")
    return counts


if __name__ == "__main__":
    import json
    print(json.dumps(self_test(), sort_keys=True))
