"""Check repeated values and ownership. Run python3 -B check.py PATH_TO_EXTENSION."""

from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys
from unittest.mock import patch


POINT, PAIR = "\U0001f680", "\ud83d\ude80"
BODY = ('A"\\\x00\n\udfff' + POINT) * 192


def require(ok, why):
    if not ok:
        raise AssertionError(why)


def reject(error, method, *args):
    try:
        method(*args)
    except error:
        return
    raise AssertionError(f"missing {error.__name__}")


def verify(writer, names, row):
    rows = sorted(zip(names, row, strict=True))
    expected = (json.dumps(rows, separators=(",", ":"), ensure_ascii=True) + "\n").encode("ascii")
    reply = writer.encode(row)
    require(type(reply) is bytes and reply == expected, "incorrect row encoding")
    return reply


def refs(row):
    return sys.getrefcount(row), tuple(sys.getrefcount(x) for x in row if type(x) is str)


def repeated(make):
    # POINT sorts last. Its JSON spelling matches PAIR on the other side of U+E000.
    names = (POINT, PAIR, "\ue000", "") + tuple(map(str, reversed(range(60))))
    tails = (POINT, PAIR, "\udfff", '"', "\x00", "\ue000", "\n", "\u0301")

    def row(shift):
        return tuple(BODY + tails[(i + shift) % len(tails)] for i in range(len(names)))

    first, same, moved = row(0), row(0), row(3)
    require(first[0] == first[8] and first[0] is not first[8], "expected distinct text")
    bad = (True,) + row(1)[1:]
    huge = (10**18 + 1,) + row(2)[1:]
    tracked = (first, same, moved, bad, huge)
    before = tuple(map(refs, tracked))
    writer = make(names)
    held = verify(writer, names, first)
    saved = bytes(bytearray(held))
    verify(writer, names, same)
    for error, invalid in ((TypeError, bad), (ValueError, huge)):
        prior = refs(invalid)
        reject(error, writer.encode, invalid)
        require(refs(invalid) == prior, "failed validation retained inputs")
    del invalid
    verify(writer, names, moved)
    require(tuple(map(refs, tracked))[:2] == before[:2], "stale tuple or string retained")
    require(sys.getrefcount(held) == sys.getrefcount(saved), "retired reply retained")
    reject(TypeError, writer.encode, bad)
    writer.clear()
    writer.clear()
    require(tuple(map(refs, tracked)) == before, "clear retained inputs")
    verify(writer, names, first)
    reject(ValueError, writer.encode, huge)
    del writer
    require(tuple(map(refs, tracked)) == before, "destruction leaked inputs")
    require(held == saved, "published snapshot changed")


def interrupted(make):
    names = tuple(f"n{i:02d}" for i in range(64))
    base = (BODY, 0, 0) + (None,) * 61
    moved = (0, ("!" + BODY)[1:], BODY) + (None,) * 61
    original = json.JSONEncoder.encode
    owner = []
    calls = 0

    def quote(encoder, text):
        nonlocal calls
        if text == BODY:
            calls += 1
            if calls in (2, 5):
                reject(RuntimeError, owner[0].clear)
                reject(RuntimeError, owner[0].encode, base)
            if calls == 3:
                raise MemoryError("second equal string failed")
        return original(encoder, text)

    with patch.object(json.JSONEncoder, "encode", quote):
        owner.append(make(names))
    try:
        writer = owner[0]
        verify(writer, names, base)
        prior = refs(moved)
        reject(MemoryError, writer.encode, moved)
        require(calls == 3 and refs(moved) == prior, "failed quote changed ownership or calls")
        verify(writer, names, base)
        verify(writer, names, moved)
        require(calls == 5, "custom quote skipped for equal strings at different positions")
    finally:
        owner.clear()


def changed_helper(make):
    """Patching a global after make must affect an already bound method."""
    names = ("a", "b", "c")
    writer = make(names)
    base, moved = (BODY, 0, 0), (None, BODY, BODY)
    saved = verify(writer, names, base)
    calls = 0
    original = json.encoder.encode_basestring_ascii

    def replacement(text):
        nonlocal calls
        if text == BODY:
            calls += 1
            if calls == 2:
                raise MemoryError("interrupted after a helper change")
            return '"custom"'
        return original(text)

    with patch.object(json.encoder, "encode_basestring_ascii", replacement):
        reject(MemoryError, writer.encode, moved)
        require(writer.encode(base) is saved, "a failed edit displaced the previous reply")
        got = writer.encode(moved)
        require(calls == 4 and got == b'[["a",null],["b","custom"],["c","custom"]]\n',
                "helper replacement was ignored")
    verify(writer, names, base)
    writer.clear()
    verify(writer, names, moved)


def collisions(make):
    # By pigeonhole, at least five keys land on the same first slot.
    bins = [[] for _ in range(64)]
    for n in range(257):
        key = ("\ud800\t" * 32) + str(n)
        bucket = bins[hash(key) & 63]
        bucket.append(key)
        if len(bucket) == 5:
            break
    names = tuple(f"row{i:03d}" for i in reversed(range(137)))
    writers = (make(names), make(names))
    for i in range(16):
        row = tuple(bucket[(j + i) % 5] if (j + i) % 3 else -(10 ** i) for j in range(len(names)))
        writer = writers[i % 2]
        got = verify(writer, names, row)
        reject(TypeError, writer.encode, (True,) + row[1:][::-1])
        require(writer.encode(row) is got, "collision displaced a snapshot")


def moving(make):
    # Move even the largest string between distant fields. Vary every prefix.
    names = tuple(f"field-{i}" for i in reversed(range(137)))
    items = (BODY, "A" * 262144, POINT * 64, PAIR * 32, "\0" * 63, "\udfff" * 65)
    writer = make(names)
    for step in range(9):
        values = [None if (i + step) % 4 else -(10 ** step) for i in range(len(names))]
        for j, text in enumerate(items):
            values[(step * 43 + j * 13) % len(names)] = ("!" + text)[1:] if step % 2 else text
        got = verify(writer, names, tuple(values))
        require(writer.encode(tuple(values)) is got, "equal input displaced a snapshot")
    writer.clear()
    verify(writer, names, tuple(values))


def shadow(make):
    names = ("a", "b")
    writer = make(names)
    verify(writer, names, (BODY, None))

    def probe(text, kind):
        raise MemoryError("interrupted type check")

    with patch.object(json.encoder, "isinstance", probe, create=True):
        reject(MemoryError, writer.encode, (None, BODY))
    verify(writer, names, (None, BODY))


def main(path):
    spec = spec_from_file_location("_fastrows", Path(path).resolve(strict=True))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    repeated(module.make)
    collisions(module.make)
    interrupted(module.make)
    changed_helper(module.make)
    moving(module.make)
    shadow(module.make)
    print("Repeated values, collisions, reference release and encoder recovery passed.")


if __name__ == "__main__":
    main(sys.argv[1])
