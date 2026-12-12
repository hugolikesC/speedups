"""Run the local differential checks with Python 3.10 or newer."""

from hashlib import sha256
from itertools import product
import json
from random import Random

if __package__:
    from . import adversarial, crossings_checks, factor_checks, order_checks, workloads_checks
    from .batches import FactoredBatch, PrefixBatch
    from .prefixes import RecordPrefix, measure, plan, restore
    from .workloads import generate_workloads
else:
    import adversarial, crossings_checks, factor_checks, order_checks, workloads_checks
    from batches import FactoredBatch, PrefixBatch
    from prefixes import RecordPrefix, measure, plan, restore
    from workloads import generate_workloads


def _require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def _reject(call, error=TypeError):
    try:
        call()
    except error:
        return
    raise AssertionError(f"expected {error.__name__}")


def _digest(row):
    return sha256(row if type(row) is bytes else row.encode("utf-8")).digest()


def _batch_case(head, tails, queries):
    data = [head + tail for tail in tails]
    mutable = list(tails)
    batch = PrefixBatch(head, mutable)
    mutable.clear()
    _require(list(batch) == data, "immutable snapshot")
    _require(len(batch) == len(data), "row count")
    _require(batch.total_units == sum(map(len, data)), "total units")
    _require(batch.stored_units == len(head) + sum(map(len, tails)), "stored units")
    for i, tail in enumerate(tails):
        first, second = batch.chunks(i)
        _require(first is head and second is tail, "shared chunks")
    _require(batch.digests() == list(map(_digest, data)), "complete digests")

    index = batch.index()
    order = sorted(range(len(data)), key=data.__getitem__)
    for q in queries:
        _require(batch.find(q) == [row.find(q) for row in data],
                 ("first positions", len(head), len(q)))
        for whole in (q, head + q):
            expected = tuple(i for i in order if data[i].startswith(whole))
            _require(index.ids(whole) == expected, "stable matching indices")
            _require(index.count(whole) == len(expected), "full query count")
        _require(index.count_tail(q) == sum(t.startswith(q) for t in tails), "tail count")
    return len(queries) * len(tails)


def _factored_case(data, queries, **kwargs):
    batch = FactoredBatch(iter(data), **kwargs)
    _require(batch.rows() == data and len(batch) == len(data), "factored reconstruction")
    _require(batch.total_units == sum(map(len, data)), "factored total")
    _require(batch.stored_units <= batch.total_units, "factored logical length")
    _require(batch.digests() == list(map(_digest, data)), "factored digests")
    for q in queries:
        _require(batch.find(q) == [row.find(q) for row in data], "factored positions")
    return len(queries) * len(data)


def _words(alphabet, maximum):
    empty = alphabet[0][:0]
    return [empty.join(p) for n in range(maximum + 1) for p in product(alphabet, repeat=n)]


def batch_checks():
    positions = random_cases = factored = 0
    rng = Random(70817)
    for alphabet in ((b"\0", b"\xff"), ("\0", "\U0010ffff")):
        heads = _words(alphabet, 4)
        queries = _words(alphabet, 5)
        tails = heads[::-1] + [heads[-1], heads[0]]
        for head in heads:
            positions += _batch_case(head, tails, queries)
        _batch_case(heads[-1], [], queries)
        x, y = alphabet
        empty = x[:0]
        # Periodic, absent, longer than the row, partial end, and near misses.
        head = x * 16384 + (x + y) * 4096
        positions += _batch_case(
            head, [x, y, x * 100, y * 100, empty, (x + y) * 1024, y + x * 100],
            [empty, (x + y) * 4096 + y, x * 16000 + y, y * 12000,
             (x + y) * 4097, head + x, head + y * 1000, y + x * 100, x + y + y],
        )
        for n in (15, 16, 17):
            tails = [(x + y) * i + y for i in range(n)]
            queries = [head[-(m - 1):] + y for m in (4095, 4096, 4097)]
            positions += _batch_case(head, tails, queries)
        for _ in range(42):
            def word(n):
                return empty.join(rng.choices(alphabet, k=rng.randrange(n + 1)))

            head = word(190)
            tails = [word(84) for _ in range(11)]
            queries = [word(35) for _ in range(9)]
            for tail in tails:
                start = rng.randrange(len(head) + 1)
                queries.append(head[start:] + tail[:rng.randrange(len(tail) + 1)])
            positions += _batch_case(head, tails, queries)
            data = [head + tail for tail in tails] + [word(60) for _ in range(4)]
            rng.shuffle(data)
            factored += _factored_case(data, queries, min_prefix=4, min_count=rng.randint(2, 5))
            random_cases += 1
    positions += _batch_case(
        "é☃\0中文e\u0301", ["🚀", "🚀", "", "x\U0010ffff", "x", "\n"],
        ["", "é", "e\u0301🚀", "é🚀", "\0中", "x", "x\U0010ffff", "\U0010ffff"],
    )
    positions += _batch_case(
        b"\xff\0", [b"", b"a", b"a\xff", b"a\xff\xff", b"b", b"\xff\xff"],
        [b"\xff", b"a\xff", b"a\xff\xff", b"a", b"\0a", b"\xff\xff"],
    )
    _factored_case([], ["", b""])
    _factored_case(["a", ""] * 3, ["", "a", "b"])
    _reject(lambda: PrefixBatch("x", "tail"))
    _reject(lambda: PrefixBatch(b"x", b"tail"))
    _reject(lambda: PrefixBatch("", [b""]))
    _reject(lambda: PrefixBatch(None, []))
    _reject(lambda: PrefixBatch(b"abc", []).find("abc"))
    _reject(lambda: PrefixBatch("a", []).index().count_tail(b""))
    _reject(lambda: PrefixBatch("a", [""]).index().ids(b"a"))
    _reject(lambda: PrefixBatch("\udfff", [""]).digests(), UnicodeEncodeError)
    _reject(lambda: FactoredBatch([]).find(1))
    _reject(lambda: FactoredBatch(["x"]).find(b""))
    return {"known_prefix_positions": positions, "random_batches": random_cases,
            "random_factored_positions": factored}


def integration_checks():
    """Check construction, ordering, factoring, search and restoration together."""
    fixtures = generate_workloads(54, scale=3)
    layouts, docs, raw = {}, [], []
    for row in fixtures:
        name = row["workload"]
        if name not in layouts:
            layouts[name] = RecordPrefix(row["prefix"], fields={"version": 1})
        docs.append(layouts[name].build(row["suffix"]))
        payload = {"version": 1, "records": row["prefix"] + row["suffix"]}
        raw.append(json.dumps(payload, ensure_ascii=False, allow_nan=False,
                              separators=(",", ":")).encode())
    _require([doc.body() for doc in docs] == raw, "compact bytes")
    _require([layouts[row["workload"]].render(row["suffix"]) for row in fixtures] == raw,
             "direct rendering")
    order = plan(docs)
    before, after = measure(docs), measure(docs, order)
    reference = sorted(range(len(raw)), key=raw.__getitem__)
    _require(after == measure(docs, reference), "native byte ordering objective")
    _require(after.shared_bytes > before.shared_bytes, "increased overlap")
    _require(restore([raw[i] for i in order], order) == raw, "order restoration")
    _factored_case(raw, [b"components", b'"text"', b"\0", "°C".encode(), b"]}"], min_prefix=24)
    return {"documents": len(raw), "bytes": after.total_bytes,
            "adjacent_before": before.shared_bytes, "adjacent_after": after.shared_bytes}


def run():
    return {
        "batches": batch_checks(), "integration": integration_checks(),
        "crossings": crossings_checks.run(),
        "factor": factor_checks.run(), "ordering": order_checks.run(),
        "json": adversarial.run(), "fixtures": workloads_checks.run(),
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
