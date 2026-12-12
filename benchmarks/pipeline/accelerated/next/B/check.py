"""Independent checks for preparing fixed JSON row labels."""

import json
import sys
from unittest.mock import patch


def _forbidden(*args, **kwargs):
    raise AssertionError("rejected label or container was inspected")


class _Label(str):
    __eq__ = __lt__ = __gt__ = __hash__ = __str__ = encode = _forbidden


class _Names(tuple):
    __iter__ = __len__ = __getitem__ = _forbidden


def _reject(error, fn, arg):
    try:
        fn(arg)
    except error:
        return
    raise AssertionError(f"expected {error.__name__}")


def _orders():
    # A supplementary scalar and its surrogate pair have the same JSON spelling.
    labels = ("", "\0", "\n", '"', "\\", "\\u0000", "a", "a\0", "a\0z",
              "e\u0301", "é", "\u2028", "\ud800", "\ud800\udc00", "\ud83d\ude00",
              "\udbff\udfff", "\udfff", "\ue000", "\U00010000", "\U0001f600",
              "\U0010ffff", "a\U0001f600", "a\ud83d\ude00")
    yield labels[::-1]
    yield tuple(sorted(labels, reverse=True))
    yield labels[::2] + labels[1::2]
    # Two-element runs on both sides of the key preparation threshold.
    # Exercise end-of-string versus NUL, saturated digits, long common
    # prefixes, truncation, wide lead characters and uneven final merges.
    for n in (30, 31, 32, 33, 63, 127):
        variants = ("", "\0", "\0\0", "\x7f", "\x80", "\xff", "\ud800", "\U0010ffff")
        for stem in ("", "α" * 70 + "\0/"):
            group = sorted(stem + "s" + variants[i % 8] + f"/longer-than-key/{i:04d}"
                           for i in range(n))
            group[:3] = [stem, stem + "\0", stem + "\0\0"]
            group[-3:] = [stem + "\ud800\udc00", stem + "\U00010000", stem + "\U0010ffff"]
            yield tuple(group[i // 2 if i % 2 == 0 else n - 1 - i // 2] for i in range(n))
    for n in (0, 1, 2, 7, 16, 31, 32, 33, 63, 64, 65, 127, 257):
        names = tuple(f"common-prefix/{i:04d}" for i in range(n))
        yield names
        if n > 1:
            yield names[::-1]
        if n > 7:
            a, b = n // 3, 2 * n // 3
            yield names[b:] + names[a:b][::-1] + names[:a]


def _refs(names):
    return sys.getrefcount(names), tuple(map(sys.getrefcount, names))


def _callbacks(make):
    original = json.JSONEncoder.encode
    seen = []
    keys = tuple(f"wide/\0{(51 * i) % 67:02d}" for i in range(67))
    order = sorted(keys)

    def fail_partway(encoder, name):
        seen.append(name)
        if name == order[35]:
            raise MemoryError("intentional label failure")
        return original(encoder, name)

    with patch.object(json.JSONEncoder, "encode", fail_partway):
        _reject(ValueError, make, keys + (keys[9],))
        _reject(TypeError, make, keys + (keys[9], _Label("invalid")))
        if seen:
            raise AssertionError("quoted before completing validation")
        _reject(MemoryError, make, keys)
    if seen != order[:36]:
        raise AssertionError("label quoting order or failure propagation")


def verify(make):
    """Compare the complete reply for each set of fields. Return the reply count."""
    saved = []
    _callbacks(make)

    def visit(writer, names, fields):
        rows = sorted(zip(names, fields, strict=True), key=lambda pair: pair[0])
        text = json.dumps(rows, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
        expected = text.encode("ascii") + b"\n"
        actual = writer.encode(fields)
        if type(actual) is not bytes or actual != expected:
            raise AssertionError(f"incorrect field order or JSON at reply {len(saved) + 1}")
        saved.append((actual, expected))

    alias = "shared\0\udfff"
    for names in _orders():
        writer = make(names)
        indexes = tuple(range(len(names)))
        visit(writer, names, indexes)
        visit(writer, names, names)
        visit(writer, names, (alias,) * len(names))
        changed = [alias] * len(names)
        for i, value in zip((0, len(names) // 2, len(names) - 1),
                            (None, -10**18, "long\U00010000" * 31)):
            if changed:
                changed[i] = value
                visit(writer, names, tuple(changed))
        writer.clear()
        visit(writer, names, indexes)
        del writer

    # All labels must be exact strings before duplicates are reported.
    _reject(TypeError, make, _Names(("x", "x")))
    for bad in (_Label("x"), None, b"x", 0):
        for names in ((bad, "x", "x"), ("x", bad, "x"), ("x", "x", bad)):
            _reject(TypeError, make, names)
    for names in (("", ""), ("\udfff", "b", "\udfff"), ("z", "y", "z")):
        _reject(ValueError, make, names)

    # Payload failures occur in sorted label order, even for reversed inputs.
    names = ("z", "a")
    writer = make(names)
    visit(writer, names, (0, 1))
    _reject(ValueError, writer.encode, (False, 10**18 + 1))
    _reject(TypeError, writer.encode, (10**18 + 1, True))
    visit(writer, names, (0, 1))

    # Prepared labels are released on both success and failure. Later calls
    # must work after every original label and its tuple have been dropped.
    labels = tuple(f"dynamic\0{i:04d}/\ud800" for i in reversed(range(37)))
    fresh = tuple(("!" + s)[1:] for s in labels)
    duplicate = fresh + (labels[0],)
    before = _refs(duplicate)
    _reject(ValueError, make, duplicate)
    _reject(TypeError, make, duplicate + (_Label("last"),))
    if _refs(duplicate) != before:
        raise AssertionError("failed construction retained labels")
    del duplicate
    before = _refs(fresh)
    writer = make(fresh)
    if _refs(fresh) != before:
        raise AssertionError("writer retained input labels")
    del fresh
    visit(writer, labels, tuple(range(len(labels))))
    del writer
    if any(actual != expected for actual, expected in saved):
        raise AssertionError("published bytes changed")
    return len(saved)


if __name__ == "__main__":
    from _fastrows import make

    print("OK.", verify(make), "complete replies plus rejection and lifetime checks.")
