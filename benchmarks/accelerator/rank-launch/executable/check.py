"""Check both command modes against a trusted local reference.py."""
import argparse
import json
from pathlib import Path
import random
import runpy
import subprocess
from tempfile import TemporaryDirectory


def row(n, label, payload, identifier, ascii_only=False):
    pair = json.dumps([label, payload], ensure_ascii=ascii_only, separators=(",", ":"))
    return f"{n}\t{pair}\t{identifier}\n".encode()


def fixtures():
    empty = row(0, "", "", " ")
    low = row(-(1 << 63), "🐳", "😀", "~" * 40)
    high = row((1 << 63) - 1, "\0", "\n", "edge")
    literal = row(0, "𐐨/", "same", "repeat")
    escaped = b'0\t["\\uD801\\uDC00\\/","\\uDBFF\\uDFFF"]\trepeat\n'
    alias = b'0\t["\\u0000","\\b\\f\\r\\n\\t\\\\\\""]\talias\n'
    a = row(0, "Straße", "z", "A")
    b = row(0, "STRASSE", "a", "B")
    data = high + literal + a + escaped + a + b + low + literal + empty + alias
    yield b"", [None, 0, 1]
    yield empty, [None, 0, 1, 2]
    yield data, [None, *range(12), 10**120]

    # Every scalar changed by this interpreter is tied with its folded
    # expansion, in both encounter orders. Test literal and escaped spellings.
    parts = []
    for code in range(0x110000):
        char = chr(code)
        other = char.casefold()
        if char != other:
            parts.extend((row(0, char, "", f"a{code}"), row(0, other, "", f"b{code}", True),
                          row(0, char, "", f"c{code}", True)))
    yield b"".join(parts), [None, 1, len(parts) // 2]

    rng = random.Random(193817)
    labels = ["", "é", "E\u0301", "è", "İ", "i\u0307", "ı", "𐐀", "𐐨", "💚", "\U0010ffff",
              "\ud7ff", "\ue000", "\0", "\r\n", 'a\\"b', "ﬃ", "FFI", "ΟΣ", "ος", "οσ",
              "x\u0085y", "\u2028", "\u2029", " ", "ß", "ss", "A" * 1300]
    for width in (1, 7, 2000):
        lines = [row(rng.randrange(width) - 3, rng.choice(labels), rng.choice(labels),
                     f"row-{i}", bool(i % 2)) for i in range(1201)]
        yield b"".join(lines), [None, 0, 1, 2, 17, 64, 513, 1199, 1201, 1202]


def malformed():
    good = b'0\t["a","b"]\tx\n'
    yield from (b"\n", good[:-1], good + b"\n", good[:-1] + b"\r\n", b"0\t\xff\n")
    for bad in (b"", b"-0", b"00", b"+2", b" 1", b"0_0", b"9223372036854775808",
                b"-9223372036854775809"):
        yield bad + good[1:]
    for bad in (b'["a", "b"]', b'["a"]', b'["a",0]', b'["a","b"] ',
                b'["\\udc00",""]', b'["\\ud800\\ud800",""]', b'["","\\uD800"]',
                b'["","\\uDFFF"]', b'["\\u1",""]', b'["\\x11",""]', b'["a\t",""]',
                b'["a","\\', b'["\x00",""]', b'["","a\r"]', b'["","a","b"]'):
        yield b"0\t" + bad + b"\tx\n"
    for bad in (b"", b"\x1f", b"\x7f", b"x" * 41, b"x\ty"):
        yield good[:-2] + bad + b"\n"


def check(binary, oracle, path):
    count = failures = 0

    def invoke(args, expected):
        for flag in ([], ["--eager"]):
            run = subprocess.run([binary, *flag, *args], capture_output=True, timeout=15)
            if expected is None:
                assert run.returncode == 1 and not run.stdout and run.stderr, (flag, args, run)
                assert b"panic" not in run.stderr
            else:
                assert not run.returncode and not run.stderr, (flag, args, run.stderr)
                assert run.stdout == expected, (flag, args, "wrong output bytes")

    for data, limits in fixtures():
        path.write_bytes(data)
        for limit in limits:
            invoke(["all" if limit is None else str(limit), path], oracle(data, limit))
            count += 2
    invoke(["0" * 5000 + "7", path], oracle(data, 7))
    invoke(["9" * 5000, path], oracle(data, None))
    for args in ([], ["-1", path], ["", path], ["+1", path], ["ALL", path], ["1", path, path]):
        invoke(args, None)
        failures += 2
    for i, bad in enumerate(malformed()):
        data = row(-5, "before", "", "safe") + bad
        try:
            oracle(data, 0)
        except ValueError:
            pass
        else:
            raise AssertionError("fixture accepted by oracle")
        path.write_bytes(data)
        invoke([("all", "0", "1")[i % 3], path], None)
        failures += 2
    print(count + 4, "valid answers matched and", failures, "invalid calls rejected")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--oracle", type=Path, required=True)
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        check(args.binary.resolve(), runpy.run_path(str(args.oracle))["reference"],
              Path(tmp) / "sample input.tsv")
