"""Offline reconstruction, algebra and specialist checks for the recorded edits."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from random import Random
import re
import sys
from weakref import ref

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import extract
import project


def require(test, message):
    if not test:
        raise AssertionError(message)


def expected(data, separators, width):
    pattern = rb"[^\n]+" if separators == b"\n" else rb"\S+"
    sizes = list(map(len, re.findall(pattern, data)))
    first = sizes[0] if sizes and data[0] not in separators else 0
    last = sizes[-1] if sizes and data[-1] not in separators else 0
    return (len(data), sum(sizes), len(sizes), sum(x > width for x in sizes),
            sum((x + width - 1) // width - 1 for x in sizes), first, last)


def same(answer, target):
    require(type(answer) is tuple and len(answer) == 7 and
            all(type(x) is int and x.bit_length() <= 128 for x in answer), "shape")
    require(answer == target, "incorrect summary")


def trim_law():
    words = [bytes(row) for n in range(5) for row in product((0, 255), repeat=n)]
    for a, b in product(words, repeat=2):
        start, stop, data = extract.splice(a, b)
        require(a[:start] + data + a[stop:] == b, "splice reconstruction")
        m = min(len(a), len(b))
        # Exhaustively maximize unchanged bytes, then prefer a longer prefix.
        best = max((p + s, p) for p in range(m + 1) for s in range(m - p + 1)
                   if a[:p] == b[:p] and a[len(a)-s:] == b[len(b)-s:])
        require((start + len(a) - stop, start) == best, "nonminimal splice")


def laws(scan, merge, separators, width):
    samples = [b"", bytes(range(256)), b" \t\n\r\v\f", b"\x80\x00\xff\r\n",
               b"a\n\n\tb c\n", b"x" * (4 * width + 1)]
    samples.extend(b" " + b"A" * n + b"\n" + b"\xff" * n + b"\r"
                   for n in (1, width - 1, width, width + 1, 2 * width, 2 * width + 1))
    for data in samples:
        target = expected(data, separators, width)
        same(scan(data), target)
        for i in range(len(data) + 1):
            a, b = scan(data[:i]), scan(data[i:])
            same(merge(a, b), target)
            j = i + (len(data) - i) // 2
            c, d = scan(data[i:j]), scan(data[j:])
            same(merge(merge(a, c), d), target)
            same(merge(a, merge(c, d)), target)


def replay(name, sample, separators, width, rows):
    initial, scan, merge, edits = sample
    require(type(initial) is bytes and type(edits) is list, "stream types")
    require(len(rows) == len(edits) + 1, "revision count")
    require(len({r[1] for r in rows}) == len(rows), "duplicate commit")
    engine = project.special(name, initial, scan, merge)
    doc, snapshots, saved = bytearray(initial), [], []
    for index, row in enumerate(rows):
        require(re.fullmatch("[a-f0-9]{40}", row[1]), "commit ID")
        if index:
            item = edits[index - 1]
            start, stop, data = item
            require(type(item) is tuple and type(start) is type(stop) is int
                    and type(data) is bytes and 0 <= start <= stop <= len(doc), "edit")
            require(item == (row[3], row[4], row[5].encode()), "recorded replacement")
            old = bytes(doc)
            doc[start:stop] = data
            require(old != doc and extract.splice(old, bytes(doc)) == item, "trimmed edit")
            result = engine.replace(*item)
        else:
            require(initial == row[3].encode(), "initial byte string")
            result = engine.value()
        current = bytes(doc)
        require(sha256(current).hexdigest() == row[2], "full snapshot SHA-256")
        snapshots.append(len(current))
        target = expected(current, separators, width)
        same(result, target)
        same(scan(current), target)
        same(merge(scan(current[:137]), scan(current[137:])), target)
        same(engine.value(), target)
        saved.append((result, target))
    for result, target in saved:
        same(result, target)
    stats = project.diagnostics(initial, edits)
    require(stats["full_snapshots"] == sum(snapshots) and stats["maximum"] == max(snapshots)
            and stats["initial"] + stats["inserted"] - stats["removed"] == len(doc),
            "snapshot byte accounting")
    print(name, stats)


def stress(name, sample, separators, width):
    _, scan, merge, _ = sample
    for seed in (1, 2):
        rng = Random(seed)
        docs = [b"", b"x" * 5011 + b"\x00\n" + bytes(range(256))]
        engines = [project.special(name, doc, scan, merge) for doc in docs]
        saved = []
        for i in range(600):
            k = i % 2
            old = docs[k]
            n = len(old)
            same(engines[k].value(), scan(old))
            a = rng.randrange(n + 1)
            b = rng.randrange(a, n + 1)
            data = rng.randbytes(rng.randrange(256))
            if i % 37 == 5:
                a, b, data = 0, n, b""
            elif i % 29 == 3:
                a, b, data = 0, n, b"x" * (width * 20) + b"\n\n"
            elif i % 13 == 6:
                data = old[a:b]
            elif i % 11 == 4:
                a = b = n
            elif i % 7 == 2:
                data = b""
            elif i % 5 == 1:
                b = a
                data = rng.choice((b"\n", b" " * width, b"\x00", b"\xff" * 500))
            docs[k] = old[:a] + data + old[b:]
            got = engines[k].replace(a, b, data)
            target = expected(docs[k], separators, width)
            same(got, target)
            same(scan(docs[k]), target)
            same(engines[k].value(), target)
            same(engines[k].value(), target)
            saved.append((got, target))
        references = list(map(ref, engines))
        del engines
        if sys.implementation.name == "cpython":
            require(all(r() is None for r in references), "retained engine")
        for result, target in saved:
            same(result, target)


def main():
    trim_law()
    rows = list(map(json.loads, (HERE / "history.jsonl").read_bytes().splitlines()))
    require(rows.pop(0) == ["byte-edits-v1", extract.TIP], "history anchor")
    require(set(r[0] for r in rows) == set(extract.FILES), "source paths")
    samples = project.cases()
    for name, path, separators, width in project.LAYOUTS:
        sample = samples[name]
        laws(sample[1], sample[2], separators, width)
        replay(name, sample, separators, width, [r for r in rows if r[0] == path])
        stress(name, sample, separators, width)
    print("OK")


if __name__ == "__main__":
    main()
