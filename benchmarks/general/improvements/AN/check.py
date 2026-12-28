"""Compare the two reviewed modules with the escape-plane implementation."""

import importlib.util
from itertools import combinations, product
import sys

from improved import improved, _memo


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def identical(left, right):
    if type(left) is not type(right):
        return False
    if type(left) is tuple:
        return len(left) == len(right) and all(
            identical(a, b) for a, b in zip(left, right))
    return left == right


def signature(row):
    return tuple(x - row[0] for x in row)


def projected(op, row):
    if op == "toll":
        return bytes(x for i, x in enumerate(row) if i not in (0, 35))
    if op == "stencil":
        return bytes(x for i, x in enumerate(row) if i not in (0, 7, 56, 63))
    return row


def discovery(payload, original, expected):
    op, rows = payload
    solve, weight = original._operation(op)
    calls = []

    def record(row):
        calls.append(1)
        return solve(row)

    assert identical(_memo(rows, record, op), expected)
    solves = len(calls)
    assert solves == len({signature(projected(op, r)) for r in rows if r})
    calls.clear()
    assert identical(original._shift_memo(rows, record, weight), expected)
    sampled = len(calls)

    # Model the wide-digit algorithm by counting its distinct classes per run
    # of equal widths after exact hits are removed.
    width = 0
    seen = set()
    wide_solves = raw = escaped = total = copied = fixed = 0
    for row in dict.fromkeys(rows):
        if not row:
            continue
        if len(row) != width:
            seen.clear()
            width = len(row)
        key = signature(row)
        if key not in seen:
            seen.add(key)
            wide_solves += 1
        raw += width
        body = projected(op, row)
        if op != "rooms":
            copied += len(body)
        if min(body) == 0 and max(body) == 255:
            fixed += 1
            if op == "rooms":
                continue
        elif any(abs(d) >= 128 for d in signature(body)):
            escaped += 1
            total += len(body)
        total += len(body)
    return dict(rows=len(rows), exact=len(set(rows)), sampled=sampled,
                wide_model=wide_solves, solves=solves, escapes=escaped, fixed=fixed,
                projected_bytes=copied, key_bytes=total, widened_bytes=2 * raw)


def altered(size, level, i, new):
    row = bytearray([level]) * size
    row[i] = new
    return bytes(row)


def additional():
    for op in ("rooms", "stencil", "toll"):
        yield "empty job", (op, ())
    yield "empty schedule", ("rooms", (b"",))
    yield "single mask", ("stencil", (bytes(range(64)),))
    yield "single toll", ("toll", (b"\xff" * 36,))
    pairs = tuple(combinations(range(4), 2))
    schedules = tuple(bytes(a + b + c) for a, b, c in product(pairs, repeat=3))
    yield "three bookings", ("rooms", schedules)
    many = bytes((0, 20)) * 270 + bytes((20, 255)) * 270
    yield "ties and wide IDs", ("rooms", (b"", many, b"", many, b"\x00\xff"))

    # Every signed difference, including the first two values outside the
    # short code. Each route crosses the changed anti-diagonal exactly once.
    extreme = tuple(bytes(max(0, d) if i // 6 + i % 6 == 5 else max(0, -d)
                          for i in range(36)) for d in range(-255, 256))
    yield "signed domain", ("toll", extreme)
    yield "anchor correction", ("toll", (
        b"\xff" + bytes(35), b"\xc8" + bytes(35), b"\xc9" + b"\x01" * 35,
        b"\0\xc8" + bytes(34), b"\x02\xcb" + b"\x03" * 33 + b"\x00",
        b"\0" * 36, b"\xff" * 36, bytes(range(36)), bytes(range(36, 72)),
        bytes(range(36)), b"\0" * 36))
    interior = [8 * i + j for i in range(1, 7) for j in range(1, 7)]
    tiles = tuple(altered(64, level, i, level + delta)
                  for i in interior for level in (0, 246) for delta in (7, 8, 9))
    yield "all stencil thresholds", ("stencil", tiles)
    checks = tuple(bytes(255 * ((i + i // 8 + parity) % 2) for i in range(64))
                   for parity in (0, 1))
    yield "contrast extremes", ("stencil", checks + (
        bytes(64), b"\xff" * 64, altered(64, 255, 27, 0), altered(64, 0, 36, 255)))
    # Opposite changes in mandatory fees. Other cells still share a shift.
    fees = tuple(bytes((i,)) + bytes(x + i for x in range(34)) + bytes((255 - i,))
                 for i in range(64))
    yield "independent fees", ("toll", fees)
    fixed = b"\x80\xff" + bytes(32)
    yield "full span with endpoint edits", ("toll", (
        b"\0" + fixed + b"\0", b"\x01" + fixed + b"\x10", bytes(36)))
    frames = tuple(bytes((i * j) % 256 if j in (0, 7, 56, 63)
                         else ((j * 17) % 96 + i) for j in range(64))
                   for i in range(64))
    yield "corner edits", ("stencil", frames)

    # Unrelated warm-up followed by two interleaved sizes, always a new offset.
    cold = tuple(bytes((0, length)) for length in range(1, 9))
    mix = tuple(bytes(x + delta for x in pattern)
                for delta in range(32)
                for pattern in ((0, 3, 2, 4, 3, 5), (1, 5, 1, 6, 6, 8, 2, 7)))
    yield "mixed widths", ("rooms", cold + mix)
    # The endpoints exhaust the byte range, precluding any nonzero shift.
    unique = tuple(bytes((0, 255, i, i + 1, 128, 255)) for i in range(100))
    yield "full span schedules", ("rooms", unique)
    yield "adverse escapes", ("rooms", tuple(row.replace(b"\xff", b"\xfe") for row in unique))


def compare(tag, payload, original, rival, saved):
    expected = original.direct(payload)
    for name, method in (("strong", original.strong), ("optimized", original.optimized),
                         ("competitor", rival.competitor), ("improved", improved)):
        result = method(payload)
        if not identical(expected, result):
            raise AssertionError((tag, name, "full answer or type mismatch"))
        saved.append((tag, name, expected, result))
    if len(payload[1]) >= 2:
        counts = discovery(payload, original, expected)
        print(tag, counts)
    else:
        print(tag, payload[0], "rows", len(payload[1]))


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Provide the reviewed trial.py and competitor.py in order")
    original = load("original", sys.argv[1])
    rival = load("rival", sys.argv[2])
    saved = []
    for seed in (1, 2):
        for case, payload in original.cases(seed).items():
            compare(f"{seed} {case}", payload, original, rival, saved)
    for tag, payload in additional():
        compare(tag, payload, original, rival, saved)
    for tag, name, expected, result in saved:
        assert identical(expected, result), (tag, name, "saved answer changed")
    print(len(saved), "full comparisons and retained replies passed")


if __name__ == "__main__":
    main()
