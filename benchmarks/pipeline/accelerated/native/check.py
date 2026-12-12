"""Build locally on explicit request and check _fastrows in a fresh interpreter."""
import gc
import json
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile
from unittest.mock import patch

LIMIT = 10**18
SPECIAL = ("\U00010000", "\ue000", "\ud800\udc00", "\0")
TEXT = SPECIAL + ("", "null", '"\\', "e\u0301", "é", "\udfff", "\ud800", "\U0010ffff",
                  "\udbff\udfff", "\u2028\u2029", "".join(map(chr, range(128))))


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def expect(error, fn, *args):
    try:
        fn(*args)
    except error:
        return
    raise AssertionError(f"expected {error.__name__}")


def oracle(names, values):
    mapping = dict(zip(names, values, strict=True))
    rows = [[name, mapping[name]] for name in sorted(mapping)]
    return (json.dumps(rows, ensure_ascii=True, allow_nan=False, separators=(",", ":")) + "\n").encode("ascii")


def visit(writer, names, values):
    expected = oracle(names, values)
    result = writer.encode(values)
    require(type(result) is bytes and result == expected, f"mismatched {len(names)} rows")
    return result, expected


def touched(*args):
    raise AssertionError("dispatched a rejected object's methods")


class TupleLike(tuple):
    __len__ = __iter__ = __eq__ = __getitem__ = touched


class TextLike(str):
    __lt__ = __eq__ = __hash__ = __str__ = touched


class IntLike(int):
    __lt__ = __eq__ = __index__ = __int__ = touched


def errors(make):
    for bad in ([], None, "a", TupleLike(("x",)), (None,), (0,), (b"x",), (TextLike("x"),)):
        expect(TypeError, make, bad)
    for bad in (("a", "a"), ("", "b", ""), ("\ud800", "a", "\ud800")):
        expect(ValueError, make, bad)

    names = TEXT[::-1]
    w = make(names)
    base = (0,) * len(names)
    visit(w, names, base)
    for bad in (None, list(base), iter(base), TupleLike(base)):
        expect(TypeError, w.encode, bad)
    for bad in ((), base[:-1], base + (None,)):
        expect(ValueError, w.encode, bad)
    wrong = (True, False, 0.0, 0j, float("nan"), IntLike(0), TextLike("x"), b"x", [], {}, ())
    attempts = [(v, TypeError) for v in wrong]
    attempts += [(v, ValueError) for v in (LIMIT + 1, -LIMIT - 1, 2**63, -(2**63), 2**500, -(2**500))]
    for i in range(len(names)):
        for bad, error in attempts:
            expect(error, w.encode, base[:i] + (bad,) + base[i + 1:])
            visit(w, names, base)
            # Fail after other entries may already have been formatted.
            expect(error, w.encode, ("new",) * i + (bad,) + (None,) * (len(names) - i - 1))
            visit(w, names, base)
            visit(w, names, ("next",) * len(names))
            visit(w, names, base)


def streams(make):
    rng = Random(47361)
    golden = b'[["\\u0000",3],["\\ud800\\udc00",2],["\\ue000",1],["\\ud800\\udc00",0]]\n'
    require(make(SPECIAL).encode((0, 1, 2, 3)) == golden, "surrogate spelling and order")
    one = make(("x",))
    integers = [s * (10**k + d) for s in (-1, 1) for k in range(19)
                for d in (-1, 0, 1) if 10**k + d <= LIMIT]
    for v in integers:
        visit(one, ("x",), (v,))
    pool = [None, *TEXT, *integers]
    for width in (0, 1, 2, 3, 7, 8, 9, 31, 32, 33, 63, 64, 65, 255, 256, 257, 1024):
        labels = list(TEXT[:width]) + [f"row/{i}" for i in range(len(TEXT), width)]
        rng.shuffle(labels)
        names = tuple(labels)
        w = make(names)
        data = [None] * width
        held = []
        for step in range(80):
            if step in (1, 37, 64):
                w.clear()
                w.clear()
            count = (0, 1, 3, width // 3, width)[step % 5]
            for i in rng.sample(range(width), min(width, count)):
                data[i] = rng.choice(pool) if step % 2 else str(rng.randrange(10**15))
            current = tuple(data)
            pair = visit(w, names, current)
            require(w.encode(current) == pair[1], "repeated tuple")
            if step % 9 == 0:
                held.append(pair)
        w.clear()
        del w
        require(all(a == b for a, b in held), "held bytes changed")


def lifetimes(make):
    names = ("end", "beginning", "other")
    w = make(names)
    s = "x" * (2**18)
    old = (s, ("!" + s)[1:], None)
    new = (s[:-1] + "\0", "\ud800", -LIMIT)
    count = sys.getrefcount
    old_refs, new_refs = count(old), count(new)
    old_text = count(old[1])
    first, expected = visit(w, names, old)
    visit(w, names, new)
    require(count(old) == old_refs and count(old[1]) == old_text, "retired tuple retained")
    w.clear()
    require(count(new) == new_refs, "clear retained the previous tuple")
    require(first == expected, "retired reply changed")
    visit(w, names, old)
    del w
    require(count(old) == old_refs, "destruction retained a tuple")


def interrupted(make):
    # Simulate a failure of the standard string encoder after earlier edits.
    original = json.JSONEncoder.encode
    holder = []

    def replace(encoder, text):
        if text == "fail":
            raise MemoryError("synthetic encoding failure")
        if text == "nested":
            expect(RuntimeError, holder[0].clear)
            expect(RuntimeError, holder[0].encode, (0, 0, 0))
        return original(encoder, text)

    names = ("a", "b", "c")
    with patch.object(json.JSONEncoder, "encode", replace):
        expect(MemoryError, make, ("a", "fail"))
        w = make(names)
    holder.append(w)
    before = (12345, "old", None)
    visit(w, names, before)
    expect(MemoryError, w.encode, ("different", 1, "fail"))
    visit(w, names, before)
    visit(w, names, ("nested", 3, None))
    holder.clear()
    gc.collect()


def check(make):
    errors(make)
    streams(make)
    lifetimes(make)
    interrupted(make)
    print("Checked escapes, numeric limits, edit streams, lifetime and failure recovery.")


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--load":
        extension = Path(sys.argv[2]).resolve()
        sys.path.insert(0, str(extension.parent))
        import _fastrows
        require(Path(_fastrows.__file__).resolve() == extension, "wrong extension loaded")
        check(_fastrows.make)
        return
    if len(sys.argv) != 1:
        raise SystemExit("usage: python3 check.py [--load PATH_TO_BUILT_EXTENSION]")
    from build import build
    with tempfile.TemporaryDirectory(prefix="fixed rows ") as tmp:
        extension = build(tmp)
        expect(ValueError, build, tmp)
        subprocess.run([sys.executable, "-I", "-B", "-X", "dev", str(Path(__file__).resolve()),
                        "--load", str(extension)], cwd=tmp, check=True)


if __name__ == "__main__":
    main()
