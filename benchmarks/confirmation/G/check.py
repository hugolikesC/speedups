"""Independent value and freshness checks, with optional direct CPU timings."""

import argparse
import json
import random
from collections import Counter
from math import prod
from statistics import median
from time import process_time_ns
from unicodedata import normalize

from cases import _media_pool, _read_mapping, cases


def reference(name, i, row):
    if name == "g-media":
        assert row.isascii()
        family, subtype = row.casefold().split("/")
        parts = subtype.rsplit("+", 1)
        return family, parts[0], parts[1] if len(parts) == 2 else ""
    if name == "g-cartons":
        stock, *sides = row.rsplit(",", 3)
        assert stock.startswith('"') and stock.endswith('"') and "," in stock
        dims = list(map(int, sides))
        volume = prod(dims)
        return stock[1:-1], volume, 2 * sum(volume // side for side in dims)
    if name == "g-departments":
        code, label = row.split("\t")
        assert code == f"P{i:06d}"
        simple = normalize("NFC", label.lower().replace("／", "/"))
        first, last = simple.split("/")
        return " ".join(first.split()), " ".join(last.split())
    assert name == "g-orders"
    doc = json.loads(row.decode("ascii"))
    assert doc["order"] == i and 2 <= len(doc["lines"]) <= 5
    pieces = []
    for count, cents in doc["lines"]:
        assert 1 <= count <= 8 and 50 <= cents <= 9999
        pieces.extend([cents] * count)
    return i, len(pieces), sum(pieces)


def check(seed):
    state = random.getstate()
    mapping = _read_mapping()
    source, pool = _media_pool(mapping)
    if source == "mimetypes.py":
        assert all(label.encode("ascii") in mapping for label in pool)
    sizes = {"g-media": len(pool), "g-cartons": 1536, "g-departments": 1280, "g-orders": 512}
    batches = cases(seed)
    replay = cases(seed)
    assert type(batches) is list and len(batches) == len(replay) == 4
    assert [case[0] for case in batches] == list(sizes)
    print(f"seed {seed}   media source {source}")
    print("batch             rows  distinct inputs / keys / results")
    for case, other in zip(batches, replay):
        assert type(case) is tuple and len(case) == 4
        name, fn, make, key = case
        rows, again, rebuilt = make(), make(), other[2]()
        n = len(rows)
        assert other[0] == name and 16 <= n == sizes[name] <= 8192
        assert all(type(x) is list for x in (rows, again, rebuilt))
        assert rows == again == rebuilt and len({id(rows), id(again), id(rebuilt)}) == 3
        payload_type = bytes if name == "g-orders" else str
        assert all(type(x) is payload_type and len(x) > 1 for x in rows)
        assert len({id(x) for x in rows + again + rebuilt}) == 3 * n

        answers = [fn(x) for x in rows]
        assert answers == [reference(name, i, row) for i, row in enumerate(rows)]
        assert answers[::-1] == [other[1](x) for x in reversed(rebuilt)]
        assert all(type(y) is tuple and all(type(z) in (str, int) for z in y) for y in answers)
        assert (key is not None) == (name == "g-departments")
        seen = {}
        for x, y in zip(rows, answers):
            k = x if key is None else key(x)
            if key is not None:
                assert k == other[3](x) == x.split("\t")[1]
            assert seen.setdefault(k, y) == y
        assert rows == again == rebuilt
        if name == "g-media":
            assert Counter(rows) == Counter(pool)
            mode, backup = _media_pool(b"")
            assert mode == "synthetic" and len(backup) == 192 and len(set(backup)) == 144
            assert all(fn(x) == reference(name, i, x) for i, x in enumerate(backup))
            assert fn("IMAGE/X-Data+Part+XML") == ("image", "x-data+part", "xml")
        elif name == "g-cartons":
            assert len(seen) <= 96
        elif name == "g-departments":
            assert len(set(rows)) == n and len(seen) <= 48 and len(set(answers)) <= 16
            a, b = "1\tCAFE\u0301 ／ TEA   CUPS", "2\tcafé/tea cups"
            assert key(a) != key(b) and fn(a) == fn(b) == ("café", "tea cups")
        else:
            assert len(set(rows)) == len(set(answers)) == n
        print(f"{name:16} {n:5}  {len(set(rows)):5} / {len(seen):4} / {len(set(answers)):4}")
    assert random.getstate() == state


def measure(seed):
    samples = {}
    for turn in range(12):
        start = process_time_ns()
        batches = cases(seed)
        end = process_time_ns()
        samples.setdefault("cases", []).append(end - start)
        offset = turn % 4
        for name, fn, make, _ in batches[offset:] + batches[:offset]:
            start = process_time_ns()
            inputs = make()
            ready = process_time_ns()
            output = [fn(x) for x in inputs]
            end = process_time_ns()
            samples.setdefault(name + " make", []).append(ready - start)
            samples.setdefault(name + " direct", []).append(end - ready)
            del output, inputs
        del batches
    print("Process CPU in microseconds, median followed by 12 observations")
    for label, values in samples.items():
        raw = " ".join(f"{v / 1000:g}" for v in values)
        print(f"{label:21} {median(values) / 1000:8.2f}   {raw}")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable checks.")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--seed", type=int, default=3701)
    cli.add_argument("--measure", action="store_true")
    args = cli.parse_args()
    check(args.seed)
    if args.measure:
        measure(args.seed)
