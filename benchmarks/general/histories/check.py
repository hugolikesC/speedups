"""Exercise split laws, stream isolation, comparisons and simulated clocks."""

from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import count, product
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial as t
from trial import h, need
import tables


def reject(fn, *args):
    try:
        fn(*args)
    except (ValueError, KeyError, TypeError):
        return
    raise AssertionError("accepted a negative control")


def cuts():
    pieces = (b"", b"if", b"w", b"hile", b"_", b"\xff", b"9", b"x" * (h.CAP + 1), b" if\n")
    for x, y, z in product(pieces, repeat=3):
        a, b, c = map(h.scan, (x, y, z))
        want = h.scan(x + y + z)
        need(h.merge(a, h.merge(b, c)) == h.merge(h.merge(a, b), c) == want, "split law")
    for raw in [b" ".join(h.WORDS), bytes(range(256)), b"if" + b"a" * 300 + b"if",
                b"\xffif\x80 if_9_elif 8if\nor\nand"]:
        for i in range(len(raw) + 1):
            need(h.merge(h.scan(raw[:i]), h.scan(raw[i:])) == h.scan(raw), "cut")


def stream_checks():
    initial = b"if for hello a b c d e f g h i j 2elif\n" * 200
    cases = h.reference((initial, initial, b"", b"while\n", initial + b"newword"))
    for job, (payload, expected) in cases.items():
        for method, replies in expected.items():
            consumed = []

            def inputs():
                for j, value in enumerate(payload):
                    consumed.append(j)
                    yield value

            seq = h.run(job, method, inputs())
            held = []
            for i in range(len(replies)):
                held.append(next(seq))
                need(len(consumed) == i+1, "read beyond current revision")
            need(list(seq) == [], "extra replies")
            t.same(held, replies)
    reject(t.same, [(True,)], [(1,)])
    reject(t.same, [(0, 1)], [(1, 0)])


def evidence():
    ref = t.collect("verify")
    ticks = count(0, 13)
    with patch.object(t, "perf_counter_ns", ticks.__next__), patch.object(t.gc, "collect", lambda *a: 0):
        measured = t.collect("measure")
    need(next(ticks) == 22 * 7 * 3 * 13, "clock positions")
    for job, row in measured["jobs"].items():
        labels = list(row["answers"])
        rounds = row["order"][1:]
        for col in zip(*rounds, strict=True):
            need(Counter(col) == Counter(labels * (6 // len(labels))), "position balance")
        need(all(v == [[26, 13]] * 6 for v in row["ns"].values()), job + " timing pairs")
    records = []
    for version in ("3.13.0", "3.15.0"):
        env = dict(python=version, machine="mock", os="test", hash_seed=t.HASH_SEED)
        item = t.seal(dict(schema=t.SCHEMA, manifest="fixture", runtime=env, **measured))
        t.verify(item, "fixture", ref)
        records.append(item)
    for field in ("answers", "order", "inputs", "detail", "ns", "warmup_ns"):
        body = deepcopy(records[0]["record"])
        row = body["jobs"]["keywords"]
        if field == "ns":
            row[field]["Direct"][2][0] = True
        elif field == "warmup_ns":
            row[field]["Package"] = [1, 2]
        else:
            row[field] = None
        reject(t.verify, t.seal(body), "fixture", ref)
    with redirect_stdout(StringIO()) as out:
        tables.render(records)
    need("Supplied score changes" in out.getvalue() and "Score discovery" in out.getvalue(),
         "report omissions")
    for name, row in measured["jobs"].items():
        if row["detail"]:
            print(name, row["detail"])


def main():
    with patch.object(t, "perf_counter_ns", side_effect=AssertionError("unexpected clock")):
        cuts()
        stream_checks()
        evidence()
    print("Snapshot reconstruction, exact answers, split laws and synthetic clocks passed.")


if __name__ == "__main__":
    main()
