"""Check the extension on generated rows with an independent Python sort."""

import json
from pathlib import Path
import random
import sys

if not __debug__:
    raise RuntimeError("Enable assertions")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rankfile

assert Path(rankfile.__file__).resolve().parent == Path(__file__).resolve().parent
rank = rankfile.rank


def key(line):
    number, pair, _ = line.split(b"\t")
    return int(number), json.loads(pair.decode("utf-8"))[0].casefold()


def check(lines):
    data = b"".join(lines)
    ordered = sorted(lines, key=key)
    assert rank(data) == b"".join(ordered)
    for limit in (None, 0, 1, 2, 3, 5, 63, 64, len(lines) // 2, len(lines), 10**100):
        result = rank(data=data, limit=limit)
        assert type(result) is bytes
        assert result == b"".join(ordered[:limit])


def row(number, label, payload, identifier, ascii_only):
    encoded = json.dumps([label, payload], ensure_ascii=ascii_only, separators=(",", ":"))
    return f"{number}\t{encoded}\t{identifier}\n".encode("utf-8")


def expect(exception, *args):
    try:
        rank(*args)
    except exception:
        return
    raise AssertionError("missing error")


def self_test():
    check([])
    a = row(1, "Straße", "first", "X", False)
    b = row(1, "STRASSE", "second", "X", True)
    c = b'1\t["Stra\\u00Dfe","\\t"]\tY\n'
    check([a])
    check([a, b, a, c, row(-3, "🧁", "before", " ", True)])
    assert rank(a + b + a + c, 3) == a + b + a
    labels = ["", "\x00t", "\b\t\n\r\f\\\"/", "A", "a", "\x7f", "\x80", "\u07ff", "\u0800",
              "x\u2028", "\ud7ff", "\ue000", "\uffff", "\U00010000", "\U0010ffff", "🍇",
              "İ", "i\u0307", "ς", "Σ", "ß", "sS", "ﬃ", "FFI", "e\u0301", "É", "\U00010400"]
    rows = [row(-1, s, "🧁\n", str(i), flag)
            for i, s in enumerate(labels) for flag in (False, True)]
    rows.extend([b'-1\t["\\u0041","b"]\tx\n', b'-1\t["\\/",""]\t~\n'])
    check(rows)
    rng = random.Random(806151)
    lo, hi = -(1 << 63), (1 << 63) - 1
    values = [lo, hi, -1, 0, 1, 2, -2, -(1 << 56), 1 << 32, 255, -256]
    for n in (7, 19, 128, 513, 2049):
        for keys in (values, [0], list(range(10, 27)), [rng.randint(lo, hi) for _ in range(n)]):
            lines = [row(rng.choice(keys), rng.choice(labels), rng.choice(labels), "~" * 40, i % 2)
                     for i in range(n)]
            rng.shuffle(lines)
            check(lines)
    for limit in (1.5, True, "1"):
        expect(TypeError, a, limit)
    expect(TypeError, bytearray(a))
    expect(ValueError, a, -10**100)
    for invalid in (b"\n", a[:-1], b'9223372036854775808\t["",""]\tx\n',
                    b'1\t["\\ud800",""]\tx\n', b'1\t["\\u123",""]\tx\n', b'1\t["\\",""]\tx\n',
                    b'1\t["\\xFF",""]\tx\n', b'1\t["\xff",""]\tx\n'):
        expect(ValueError, a + invalid)
    assert rank(a + b, 1) == a


if __name__ == "__main__":
    self_test()
    print("Stable byte-for-byte ordering checks passed")
