"""Run python3 -B check.py PATH_TO_EXTENSION in a fresh GIL-enabled CPython."""

from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
from random import Random
import subprocess
import sys


LOW, HIGH = -(1 << 63), (1 << 63) - 1
TEXT = "".join(map(chr, range(128))) + "\x80\u07ff\u0800\u2028\u2029\ud7ff\ue000\uffff\U00010000\U0010ffff"
VALUES = (None, True, 1, False, 0, LOW, HIGH, -1, -2, "", TEXT, "e\u0301", "é")


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def identity(record):
    return tuple((id(k), id(v)) for k, v in record.items())


def visit(writer, record):
    expected = json.dumps(record, ensure_ascii=False, allow_nan=False,
                          separators=(",", ":")).encode("utf-8")
    before = identity(record)
    refs = sys.getrefcount(record)
    answer = writer.encode(record)
    require(type(answer) is bytes and answer == expected, "incorrect UTF-8 object")
    require(sys.getrefcount(record) == refs, "retained caller dictionary")
    require(identity(record) == before, "changed input or insertion order")
    return answer, expected


def streams(make):
    a, b = make(), make()
    record = {}
    held = [visit(a, record)]
    for value in VALUES:
        record[""] = value
        held.append(visit(a, record))
    rng = Random(1)
    names = ["", TEXT, "é", "e\u0301", "\0", '"\\', "𐀀"] + [f"field{i}" for i in range(260)]
    for width in (1, 8, 31, 32, 33, 255, 256, 257, len(names), 2, 0):
        order = names[:width]
        rng.shuffle(order)
        record.clear()
        record.update((k, rng.choice(VALUES)) for k in order)
        held.append(visit(a, record))
        fresh = {("!" + k)[1:]: v for k, v in record.items()}
        held.append(visit(a, fresh))
        if order:
            key = order[0]
            record[key] = record.pop(key)
            held.append(visit(a, record))
            record[key] = TEXT + key
            held.append(visit(b, record))
            held.append(visit(a, record))
            require(b.clear() is None, "clear must return None")
            held.append(visit(a, fresh))
    record.clear()
    a.clear()
    del a, b
    require(all(actual == expected for actual, expected in held), "prior reply changed")


def trap(*args, **kwargs):
    raise AssertionError("unsupported object's method called")


class Key(str):
    armed = False
    __eq__ = __ne__ = __str__ = __repr__ = encode = trap

    def __hash__(self):
        return trap() if self.armed else str.__hash__(self)


class Number(int):
    __int__ = __index__ = __hash__ = __eq__ = __repr__ = trap


class Record(dict):
    items = __len__ = __iter__ = __getitem__ = __eq__ = trap


def reject(writer, record, error):
    try:
        writer.encode(record)
    except error:
        return
    raise AssertionError(f"missing {error.__name__}")


def failures(make):
    writer = make()
    key = Key("same")
    unsupported = {key: "ok", "end": 1}
    key.armed = True
    good = {"same": "ok", "end": 1}
    visit(writer, good)
    for wrong in (None, [], Record(good), unsupported, {0: 1}, {b"x": 2}, {None: 0}):
        reject(writer, wrong, TypeError)
        visit(writer, good)
    for value in (key, Number(1), 1.0, float("nan"), b"", [], {}, ()):
        reject(writer, {"same": TEXT, "end": value}, TypeError)
        visit(writer, good)
    for value in (LOW - 1, HIGH + 1, 1 << 4096, -(1 << 4096),
                  "\ud800", TEXT + "\udfff", "\ud83d\ude03"):
        reject(writer, {"same": TEXT, "end": value}, ValueError)
        if type(value) is str:
            reject(writer, {"same": TEXT, value: 0}, ValueError)
        visit(writer, {"same": "ok", "end": False})
        visit(writer, good)


def reorders(make):
    # By pigeonhole one of 32 starting buckets gets at least 16 keys.
    # More than eight probes force some misses even on a pure permutation.
    bins = [[] for _ in range(32)]
    for i in range(32 * 15 + 1):
        key = f'cluster"\0{i}'
        names = bins[hash(key) & 31]
        names.append(key)
        if len(names) == 16:
            break
    w = make()
    data = {k: VALUES[i % len(VALUES)] for i, k in enumerate(names)}
    held = []
    for i in range(len(names)):
        order = names[i:] + names[:i]
        d = {("!" + k)[1:]: data[k] for k in order}
        held.append(visit(w, d))
        d[order[0]] = TEXT * (i % 4)
        d[order[10]] = 10 ** i
        held.append(visit(w, d))
        reject(w, {**d, "bad": "\udfff"}, ValueError)
        visit(w, data)
    require(all(actual == expected for actual, expected in held), "permuted snapshots changed")


def refs(items):
    return tuple(sys.getrefcount(item) for item in items)


def release(make):
    records = [{f"field{i}": TEXT * (10 + i), f"value{i}": HIGH - i} for i in range(8)]
    bad = {f"partial{len(records)}": TEXT * len(records), "invalid": HIGH + len(records)}
    tracked = [x for d in records + [bad] for x in (d, *d, *d.values())]
    before = refs(tracked)
    writer = make()
    retired = {TEXT * 40: TEXT * 50, "name": HIGH - 100}
    old = [retired, *retired, *retired.values()]
    old_refs = refs(old)
    visit(writer, retired)
    visit(writer, {"different": 1})
    require(refs(old) == old_refs, "retained retired fields after a schema change")
    for action in ("clear", "reject", "destroy"):
        replies = [visit(writer, d)[0] for d in records]
        copies = [bytes(bytearray(r)) for r in replies]
        if action == "reject":
            reject(writer, bad, ValueError)
        if action == "destroy":
            del writer
        else:
            require(writer.clear() is None and writer.clear() is None, "clear failed")
        require(refs(tracked) == before, "retained inputs")
        require(refs(replies) == refs(copies) and replies == copies, "retained or changed bytes")


def check(path):
    spec = spec_from_file_location("_fastobjects", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    streams(module.make)
    failures(module.make)
    reorders(module.make)
    release(module.make)
    print("UTF-8 snapshots, reorders, collisions, validation and reference checks passed.")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--child":
        check(sys.argv[2])
    elif len(sys.argv) == 2:
        path = Path(sys.argv[1]).resolve(strict=True)
        subprocess.run([sys.executable, "-B", "-I", "-bb", "-X", "dev",
                        str(Path(__file__).resolve()), "--child", str(path)], check=True)
    else:
        raise SystemExit("usage: python3 -B check.py PATH_TO_EXTENSION")
