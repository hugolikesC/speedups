"""Check a supplied _fastobjects library in an isolated CPython process."""

from importlib.machinery import ExtensionFileLoader
import importlib.util
import json
from pathlib import Path
from random import Random
import subprocess
import sys


MINIMUM = -(1 << 63)
MAXIMUM = (1 << 63) - 1


def check(writer, record):
    before = [(id(k), id(v)) for k, v in record.items()]
    got = writer.encode(record)
    assert type(got) is bytes
    assert before == [(id(k), id(v)) for k, v in record.items()]
    expected = json.dumps(
        record, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    ).encode("utf-8")
    assert got == expected, (len(got), got[:80], len(expected), expected[:80])
    return got, expected


def reject(writer, record, error):
    # Use one call site. CPython can borrow references differently at two sites.
    def count():
        return sys.getrefcount(record)

    before = count() if type(record) is dict else None
    try:
        writer.encode(record)
    except error:
        pass
    else:
        raise AssertionError(f"expected {error.__name__}")
    if before is not None:
        assert count() == before
    check(writer, {"z": -1, "": False, "a": "recovered\n"})


def strings(writer):
    check(writer, {})
    check(writer, {"": "", "é": "e\u0301", "e\u0301": "é", "/": "\u2028\u2029"})
    # Exercise all scalars as keys and values in both long and short strings.
    for lo, hi in ((0, 0xD800), (0xE000, 0x110000)):
        for start in range(lo, hi, 2048):
            text = "".join(map(chr, range(start, start + 2048)))
            check(writer, {text: text})
            pieces = [text[i:i + 16] for i in range(0, 2048, 16)]
            check(writer, dict(zip(pieces, reversed(pieces))))
    for last in ("é", "π", "🪐"):
        for n in (14, 15, 16):
            check(writer, {last + "\0" * n: "\x1f" * n + last})
    # Move special bytes across short tails and full word boundaries.
    for n in range(1, 26):
        for pos in range(n):
            parts = ["#" * pos + c + "]" * (n - 1 - pos)
                     for c in ('"', "\\", "\0", "\x1f", "\n", "\x7f", "π", "🪐")]
            check(writer, dict(zip(parts, reversed(parts))))
    # Exact fits, adjacent spills, long expansions and more than one relocation.
    for cap in (2048, 4096, 8192):
        for delta in range(-3, 36):
            pad = "x" * (cap - delta)
            check(writer, {pad: MINIMUM})
            check(writer, {pad: MINIMUM, "": True, "\x01": pad + "\n\\"})
            check(writer, {pad + "\0": "\0" * 900, "a": "Ω\n" * 2048})
    for bad in ("\ud800", "\udfff", "\ud83e\ude90", "é\0\udc37z", "🪐\ud800",
                "x" * 15 + "\udfff", "x" * 16 + "\udfff", "\ud800" + "⚙" * 64):
        reject(writer, {"prefix": "\0" * 800, bad: True}, ValueError)
        reject(writer, {"prefix": "\0" * 800, "end": bad}, ValueError)


def numbers(writer):
    check(writer, {"z": MINIMUM, "a": MAXIMUM, "": 0, "b": -1})
    for exp in range(19):
        values = [sign * (10**exp + offset)
                  for sign in (1, -1) for offset in (-1, 0, 1)]
        check(writer, {str(i): value for i, value in enumerate(values)})
    # Exercise every padded four-digit suffix and internal zero groups.
    for base in range(0, 10_000, 100):
        check(writer, {str(i): 10**16 + 10**8 * i + i for i in range(base, base + 100)})
    for bad in (MINIMUM - 1, MAXIMUM + 1, 1 << 8192, -(1 << 8192)):
        reject(writer, {"spill": "λ" * 2000, "n": bad}, ValueError)


def wrong_types(writer):
    calls = []
    armed = False

    def trap(*args, **kwargs):
        calls.append(True)
        raise AssertionError("dispatched to a rejected object")

    class Guard:
        __slots__ = ()
        __repr__ = __str__ = __int__ = __index__ = __float__ = __bytes__ = trap
        __eq__ = __lt__ = __ne__ = __bool__ = __len__ = __iter__ = trap
        __getitem__ = items = keys = values = encode = __getattribute__ = trap

        def __hash__(self):
            if armed:
                trap()
            return object.__hash__(self)

    class Map(Guard, dict):
        pass

    class Text(Guard, str):
        pass

    class Number(Guard, int):
        pass

    hostile = (Guard(), Text("key"), Number(1))
    records = [{k: 1} for k in hostile + (None, False, 1, 1.5, (), b"x")]
    armed = True
    for obj in (Map(a=1), Guard(), None, (), [], "{}", b"{}"):
        reject(writer, obj, TypeError)
    for record in records:
        reject(writer, record, TypeError)
    reject(writer, {"first": "a" * 4200, None: 1}, TypeError)
    for obj in hostile + (Map(), 0.0, float("nan"), float("inf"), [], (), {}, b""):
        reject(writer, {"first": "a" * 4200, "last": obj}, TypeError)
    assert not calls


def mutations(make, writer):
    other = make()
    assert writer is not other
    random = Random(37)
    record = {"z": None, "a": True, "": 1}
    held = []
    for value in (True, 1, False, 0, None, "", "0"):
        record[""] = value
        held.append(check(writer, record))
    for step in range(180):
        key = "λ" + str(random.randrange(32))
        record.pop(key, None)
        record[key] = random.choice((None, True, False, random.randint(MINIMUM, MAXIMUM),
                                     "⚙" * random.randrange(20) + '"\t'))
        held.append(check(writer, record))
        if step % 9 == 0:
            record["z"] = record.pop("z")
            held.append(check(other, record))
            assert writer.clear() is None
            assert writer.clear() is None
    record.clear()
    check(other, record)
    assert other.clear() is None
    del other
    assert all(reply == expected for reply, expected in held)

    # Instance dictionaries may use split storage and distinct key order.
    class Row:
        pass

    a, b = Row(), Row()
    a.first, a.last = "one", 2
    b.last, b.first = 3, "four"
    check(writer, vars(a))
    check(writer, vars(b))
    del a.first
    a.first = 5
    check(writer, vars(a))


def references(writer):
    key, value = ("field" * 10 + str(i) for i in range(2))
    record = {key: value}

    def counts():
        return tuple(map(sys.getrefcount, (record, key, value)))

    before = counts()
    reply = writer.encode(record)
    assert counts() == before
    assert writer.clear() is None
    assert counts() == before
    assert reply == check(writer, record)[0]
    record["bad"] = []
    reject(writer, record, TypeError)
    assert counts() == before


def run(path):
    if not __debug__:
        raise RuntimeError("the isolated checker requires assertions")
    loader = ExtensionFileLoader("_fastobjects", str(path))
    spec = importlib.util.spec_from_file_location(loader.name, path, loader=loader)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert Path(module.__file__).resolve() == path
    writer = module.make()
    strings(writer)
    numbers(writer)
    wrong_types(writer)
    mutations(module.make, writer)
    references(writer)
    print("PASS  Unicode, escaping, growth, integers, rejection, mutation and ownership")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--child":
        run(Path(sys.argv[2]))
    elif len(sys.argv) == 2:
        library = Path(sys.argv[1]).resolve(strict=True)
        subprocess.run([sys.executable, "-I", "-B", "-bb", "-X", "dev",
                        str(Path(__file__).resolve()), "--child", str(library)], check=True)
    else:
        raise SystemExit("usage: python3 -B check.py path/to/_fastobjects.so")
