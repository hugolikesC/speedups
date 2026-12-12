"""Black-box checks for compact, insertion-ordered UTF-8 JSON objects."""

import json
from importlib.machinery import EXTENSION_SUFFIXES
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import subprocess
import sys


def _hostile():
    calls = []

    def forbidden(*args, **kwargs):
        calls.append(True)
        raise AssertionError("unsupported object method invoked")

    class Text(str):
        __eq__ = __ne__ = __lt__ = __gt__ = __str__ = __repr__ = encode = forbidden

        def __hash__(self):
            if armed:
                forbidden()
            return str.__hash__(self)

    class Number(int):
        __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = __index__ = __int__ = forbidden
        __str__ = __repr__ = __bool__ = forbidden

    class Record(dict):
        __len__ = __iter__ = __getitem__ = __eq__ = items = keys = values = forbidden

    # Constructing the dict itself legitimately hashes the key once.
    armed = False
    bad_key = {Text("key"): 1}
    armed = True
    pairs = (({"key": 1}, bad_key), ({"key": 1}, {"key": Number(1)}),
             ({"key": "v"}, {"key": Text("v")}), ({}, Record()))
    return pairs, calls


def _shape(record):
    if type(record) is dict:
        return tuple((id(k), id(v)) for k, v in record.items())
    return None


def verify(make):
    """Return the number of successful replies checked, including recovery."""
    left, right = make(), make()
    held = []
    hostile, calls = _hostile()

    def check(writer, record):
        before = _shape(record)
        text = json.dumps(record, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        expected = text.encode("utf-8")
        actual = writer.encode(record)
        if type(actual) is not bytes or actual != expected:
            raise AssertionError(f"incorrect JSON at reply {len(held) + 1}")
        if _shape(record) != before:
            raise AssertionError("record changed during encoding")
        held.append((actual, expected))

    def reject(error, record):
        before = _shape(record)
        try:
            left.encode(record)
        except error:
            pass
        else:
            raise AssertionError(f"expected {error.__name__}")
        if calls or _shape(record) != before:
            raise AssertionError("rejection invoked user code or modified input")

    def clear(writer):
        if writer.clear() is not None:
            raise AssertionError("clear must return None")

    clear(left)
    data = {}
    check(left, data)
    controls = "".join(map(chr, range(32))) + '"\\\x7f'
    edges = "\x80\u07ff\u0800\ud7ff\ue000\uffff\U00010000\U0010ffff"
    data.update({"z": 1, "": controls, edges: None, "é": "e\u0301",
                 "e\u0301": "é", controls: edges, "\0": "\u2028\u2029"})
    check(left, data)
    check(right, data)
    data["z"] = data.pop("z")
    check(left, data)
    check(right, dict(reversed(list(data.items()))))
    data["renamed\0"] = data.pop("")
    check(left, data)
    for value in (True, 1, False, 0, None, "", -(1 << 63), (1 << 63) - 1, edges):
        data["z"] = value
        check(left, data)
    clear(right)
    clear(right)
    check(left, data)
    data.clear()
    check(right, data)
    check(left, data)

    for good, bad in hostile:
        check(left, good)
        reject(TypeError, bad)
        check(left, good)

    base = {"first": "old", "second": None, "last": 1}
    check(left, base)
    for bad in (None, [], (), "{}", {0: 1}, {True: None}, {b"key": "v"}):
        reject(TypeError, bad)
        check(left, base)
    for error, invalid in (
        (TypeError, (1.0, float("nan"), float("inf"), 1j, b"", (), [], {})),
        (ValueError, (1 << 63, -(1 << 63) - 1, 1 << 300, -(1 << 300),
                      "\ud800", "tail\udfff", "\ud800\udc00")),
    ):
        for value in invalid:
            reject(error, {"first": edges, "second": False, "last": value})
            check(left, base)
    for key in ("\ud800", "a\udfff", "\ud83d\ude00"):
        reject(ValueError, {"first": "changed", key: 1})
        check(left, base)
    clear(left)
    check(left, {"": None, "new": controls})
    check(right, base)
    clear(right)

    # Exercise each byte alignment and partial final blocks. High-bit lanes
    # surround characters that have both short and six-byte JSON escapes.
    for i in range(17):
        row = {}
        for j, c in enumerate(controls + edges + "/"):
            key = "x" * i + c + str(j)
            row[key] = "雪" + "z" * i + c + "🙂" + c + "q" * (16 - i)
        check(left, row)
        check(left, dict(reversed(tuple(row.items()))))

    for length in (1, 7, 8, 15, 16, 17, 31):
        for char in edges:
            s = char * length
            check(left, {s: s, "short": s + '\n"', "long": s + "\x1f"})
        reject(ValueError, {"x": "😀" * (length - 1) + "\ud800"})
        check(left, base)

    numbers = [sign * (10**k + delta) for sign in (-1, 1) for k in range(19)
               for delta in (-1, 0, 1)]
    numbers.extend((-(1 << 63), (1 << 63) - 1))
    for x in numbers:
        check(right, {"": x, "other": 10**18 - abs(x) // 10})

    # Shrinking a prefix, growing new slots and failing late in a growth
    # frame all exercise the boundary between current and spare storage.
    row = {}
    for n in (1, 3, 5, 4, 12, 8, 48, 10, 0, 95, 96, 4):
        row.clear()
        row.update((str(i), i) for i in range(n))
        check(left, row)
    larger = {str(i): i for i in range(211)}
    reject(ValueError, {**larger, "tail": -(1 << 63) - 1})
    check(left, row)
    check(left, larger)

    rng = Random(35791)
    keys = ["", edges, controls] + [f"name/{i}" for i in range(60)]
    pool = [None, True, False, 1, 0, edges, "", controls, "a" * 129, *numbers]
    for t in range(180):
        if t % 29 == 0:
            row.clear()
        for k in rng.sample(keys, t % 16):
            if rng.randrange(4) == 0:
                row.pop(k, None)
            else:
                row[k] = rng.choice(pool)
        if t % 37 == 0:
            clear(left)
        check(left, row)
        if t % 9 == 0:
            check(right, row)
            check(left, dict(row))
    if any(actual != expected for actual, expected in held):
        raise AssertionError("a later operation changed an earlier reply")
    return len(held)


def lifetimes(make):
    def refs(items):
        return tuple(map(sys.getrefcount, items))

    record = {f"key-{i}" * 17: f"text-{i} 漢" * 21 for i in range(13)}
    watched = (record, *record, *record.values())
    expected = refs(watched)
    for action in ("replace", "clear", "destroy"):
        writer = make()
        result = writer.encode(record)
        if refs(watched)[0] != expected[0]:
            raise AssertionError("retained the caller dictionary")
        copy = bytes(bytearray(result))
        if action == "replace":
            writer.encode({})
        elif action == "clear":
            writer.clear()
        else:
            del writer
        if refs(watched) != expected:
            raise AssertionError("retained input after " + action)
        if result != copy or sys.getrefcount(result) != sys.getrefcount(copy):
            raise AssertionError("changed or retained reply after " + action)


def run(path):
    if not path.name.endswith(tuple(EXTENSION_SUFFIXES)):
        raise ValueError("expected a compiled CPython extension")
    spec = spec_from_file_location("_fastobjects", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    if Path(module.__file__).resolve() != path:
        raise AssertionError("loaded another extension")
    count = verify(module.make)
    lifetimes(module.make)
    print("OK.", count, "exact replies plus rejection, recovery and lifetime checks.")


if __name__ == "__main__":
    if len(sys.argv) == 2:
        library = Path(sys.argv[1]).resolve(strict=True)
        subprocess.run([sys.executable, "-I", "-B", "-bb", "-X", "dev",
                        str(Path(__file__).resolve()), "--child", str(library)], check=True)
    elif len(sys.argv) == 3 and sys.argv[1] == "--child":
        run(Path(sys.argv[2]).resolve(strict=True))
    else:
        raise SystemExit("usage: python3 -B check.py PATH_TO_COMPILED_EXTENSION")
