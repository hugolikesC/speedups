"""Exercise mixed updates on one explicitly selected local _fastrows build."""

import gc
import json
from pathlib import Path
from random import Random
import sys


def require(ok, reason):
    if not ok:
        raise AssertionError(reason)


def expect(error, fn, *args):
    try:
        fn(*args)
    except error:
        return
    raise AssertionError(("missing exception", error))


def reference(names, row):
    pairs = sorted(zip(names, row, strict=True))
    reply = json.dumps(pairs, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    return (reply + "\n").encode("ascii")


def interruption(make):
    # Keep the normal bound encoder intact. Interrupt its escaped-string call
    # after both direct ASCII and numeric patches have already been staged.
    names = ("a", "b", "c", "d", "e", "f")
    writer = make(names)
    old = ("alpha", 8, None, 9, "\n", "end")
    before = writer.encode(old)
    attempt = ("x" * 38, -10**18, "abc", 123456789012345678, "\tbreak", None)
    calls = []

    def profile(frame, event, arg):
        if event == "call" and frame.f_code is json.JSONEncoder.encode.__code__:
            text = frame.f_locals["o"]
            calls.append(text)
            if text == "\tbreak":
                expect(RuntimeError, writer.clear)
                expect(RuntimeError, writer.encode, old)
                raise MemoryError("forced fallback interruption")

    previous = sys.getprofile()
    sys.setprofile(profile)
    try:
        expect(MemoryError, writer.encode, attempt)
    finally:
        sys.setprofile(previous)
    require(calls == ["\tbreak"], ("fallback dispatch", calls))
    require(writer.encode(old) == before == reference(names, old), "interrupted edit")
    for row in (old[:-1] + ("after",), attempt, old, attempt[::-1], old):
        require(writer.encode(row) == reference(names, row), ("recovery", row))
    require(before == reference(names, old), "held reply changed")
    writer.clear()


def widths(make):
    names = ("a", "b", "c", "d")
    writer = make(names)
    rows = [
        ("", "a", None, "é"),
        (10, 111, -123, 10000000),  # all old payload widths preserved
        (99, 222, -222, 99999999),
        (1, 3333, -222, 99999999),  # unchanged total length, changed offsets
        (99, 222, -222, 99999999),
        ('"', "", "\t", "a"),
        (1000, -1, 9999, 123),
    ]
    for row in rows:
        require(writer.encode(row) == reference(names, row), ("widths", row))
    # If a failed edit prematurely updates the numeric cache, retrying its
    # first three values can silently leave the old bytes in place.
    prefix = (2000, -2, 8888)
    expect(TypeError, writer.encode, prefix + (True,))
    row = prefix + (456,)
    require(writer.encode(row) == reference(names, row), "numeric rollback")


def mixed(make):
    rng = Random(634844)
    limit = 10**18
    numbers = [n for i in range(19) for sign in (1, -1) for delta in (-1, 0, 1)
               if abs(n := sign * (10**i + delta)) <= limit]
    numbers += [sign * (10**15 + 10**4 * i + i) for sign in (1, -1) for i in range(100)]
    numbers += [rng.randint(-limit, limit) for _ in range(1200)]
    names = ("z", "a", "\uffff", "plain", "\x00", "%d", "\ud800\udc00", "\U00010000")
    ordered = sorted(range(len(names)), key=names.__getitem__)
    writer = make(names)
    held = []
    old = ("old",) * len(names)
    before = writer.encode(old)
    invalid = ((True, TypeError), (False, TypeError), (1.0, TypeError), (b"", TypeError),
               (1 << 551, ValueError), (-limit - 1, ValueError), (limit + 1, ValueError),
               (-2**63, ValueError))
    special = ("\x00", "\r", '"', "\\", "\x7f", "Ω", "\u2028", "\udfff", "\U0010ffff")
    for step, value in enumerate(numbers):
        normal = "abcXYZ %~:/[,{}]" * (step % 55)
        escaped = normal + special[step % len(special)]
        row = [value, normal, -value, escaped, None, str(value), step**3, "%s"]
        k = step % len(row)
        row = tuple(row[k:] + row[:k])
        bad, error = invalid[step % len(invalid)]
        pos = ordered[(3 * step + step // 8) % len(ordered)]
        expect(error, writer.encode, row[:pos] + (bad,) + row[pos + 1:])
        require(writer.encode(old) == before, ("corrupt previous reply", step))
        if step % 7 == 0:
            changed = old[:4] + (step,) + old[5:]
            require(writer.encode(changed) == reference(names, changed), ("bad patch", step))
        answer = writer.encode(row)
        require(type(answer) is bytes and answer == reference(names, row), ("update", step))
        if step % 13 == 0:
            held.append((row, answer))
        if step % 29 == 0:
            writer.clear()
            writer.clear()
            require(writer.encode(row) == answer, ("clear", step))
        old, before = row, answer
    del writer
    gc.collect()
    require(all(reply == reference(names, row) for row, reply in held), "held replies changed")
    return len(numbers)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -I -B -S check.py PATH_TO_TRUSTED_EXTENSION")
    path = Path(sys.argv[1]).resolve(strict=True)
    sys.path.insert(0, str(path.parent))
    import _fastrows

    require(Path(_fastrows.__file__).resolve() == path, "wrong extension loaded")
    interruption(_fastrows.make)
    widths(_fastrows.make)
    count = mixed(_fastrows.make)
    print(f"Passed interrupted fallback, integer widths and {count:,} mixed updates after failures.")
