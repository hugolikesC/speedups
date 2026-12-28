"""Full-output checks for the fixed-mixture trial. No timing or dependencies."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random


spec = spec_from_file_location("mixture_trial", Path(__file__).with_name("trial.py"))
trial = module_from_spec(spec)
spec.loader.exec_module(trial)


def require(condition, details):
    if not condition:
        raise AssertionError(details)


def plain(item, depth=0):
    require(depth <= 12, "depth")
    if type(item) is tuple:
        for part in item:
            plain(part, depth + 1)
    elif type(item) is int:
        require(item.bit_length() <= 256, "integer")
    elif type(item) is str:
        require(item.isascii(), "ASCII")
    else:
        require(type(item) in (bytes, bool, type(None)), type(item))
    if not depth:
        require(len(repr(item)) < (1 << 20), "representation")


def oracle(payload):
    """Raw application definitions without packed fields, indices or deltas."""
    kind, rows, catalog, batches = payload
    live = list(catalog)
    snapshots = []
    for batch in ((), *batches):
        for key, replacement in batch:
            live[key] = replacement
        if kind == "light":
            result = tuple(bytes(sum(w * lamp[c] for w, lamp in zip(row, live)) // 256
                                 for row in rows) for c in (0, 1, 2))
        elif kind == "kit":
            weights = [-((tare - gross) // units) for gross, tare, units in live]
            result = tuple(sum(n * gram for n, gram in zip(row, weights)) for row in rows)
        elif kind == "log":
            enabled = {i for i, (level, muted) in enumerate(live) if level > 2 and not muted}
            result = bytes(sum(event in enabled for event in row) >= 8 for row in rows)
        else:
            raise AssertionError(kind)
        snapshots.append(result)
    return tuple(snapshots)


def compare(payload):
    plain(payload)
    reference = oracle(payload)
    plain(reference)
    for fn in (trial.optimized, trial.strong, trial.direct):
        result = fn(payload)
        plain(result)
        require(result == reference, (payload[0], fn.__name__))
    # Force the packed path even where the shape heuristic declines it.
    kind, rows, _, _ = payload
    if kind != "log" or all(len(row) <= 255 for row in rows):
        require(trial._packed(payload) == reference, "forced packed route")
    return reference


def boundaries():
    for kind in ("light", "kit", "log"):
        compare((kind, (), (), ((), ())))
        compare((kind, (b"", b""), (), ()))

    black, white = bytes(3), b"\xff" * 3
    red, blue = b"\xff\0\0", b"\0\0\xff"
    compare(("light", (b"\xff\1", b"\1\xff", b"\0\0", b"\x80\x80"),
             (white, white), ((), ((0, red),), ((0, blue), (1, black)),
                              ((0, black), (0, white), (1, white)), ())))

    hi, lo = (65535, 0, 1), (14, 14, 2)
    maximum = b"\xff" * 256
    costs = compare(("kit", (maximum, bytes(256), maximum, bytes(range(256))),
                     (hi,) * 256, (((255, lo), (0, lo)), ((0, hi), (255, hi)),
                                    tuple((i, lo) for i in range(256)), ((255, (1, 0, 2)),))))
    require(costs[0][0] == 256 * 255 * 65535 and costs[0] == costs[2], "32-bit total")

    on, off = (4, False), (4, True)
    rows = (b"", b"\xff" * 7, b"\xff" * 8, b"\xff" * 255, bytes(range(256)))
    edits = (((255, on),), ((255, off), (255, on)), ((255, off),), ())
    for windows in (rows[:-1], rows + (b"\xff" * 309,)):
        flags = compare(("log", windows, (off,) * 256, edits))
        require(flags[1][:4] == b"\0\0\1\1" and flags[1] == flags[2], "threshold")
    compare(("log", (b"\0" * 512, b"\1" * 8), (on, off), (((0, off), (1, on)),)))


def variations(seed):
    rng = Random(seed)
    pick = rng.randrange
    for n in (1, 2, 5, 13, 32):
        for kind in ("light", "kit", "log"):
            def record():
                if kind == "light":
                    return bytes(pick(256) for _ in range(3))
                if kind == "kit":
                    tare = pick(100)
                    return tare + pick(65536), tare, 1 + pick(15)
                return pick(6), bool(pick(2))

            def row():
                if kind == "light":
                    shares = bytearray(n)
                    for _ in range(pick(256)):
                        shares[pick(n)] += 1
                    return bytes(shares)
                if kind == "kit":
                    return bytes(pick(256) for _ in range(n))
                return bytes(pick(n) for _ in range(pick(256)))

            catalog = tuple(record() for _ in range(n))
            rows = tuple(row() for _ in range(11))
            key = pick(n)
            random_edits = tuple(tuple((pick(n), record()) for _ in range(size))
                                 for size in (1, n, 0, 3, 1, 2 * n, 2))
            edits = ((), ((key, catalog[key]),), ((key, record()), (key, catalog[key])),
                     *random_edits, tuple(enumerate(catalog)))
            replies = compare((kind, rows, catalog, edits))
            require(replies[0] == replies[3] == replies[-1], "restored catalog")


def main():
    labels = trial.label()
    plain(labels)
    require(type(labels) is tuple and len(labels) == len(set(labels)) == 4 and
            all(type(name) is str and 0 < len(name) <= 80 for name in labels), "labels")
    boundaries()
    previous = {}
    for seed in (1, 2):
        cases = trial.cases(seed)
        require(type(cases) is dict and tuple(cases) == ("first", "second", "third", "adverse"),
                "case names")
        for name, payload in cases.items():
            answers = compare(payload)
            require(len(set(answers)) > 1 and previous.get(name) != answers, "seed diversity")
            previous[name] = answers
            kind, rows, catalog, batches = payload
            cut = len(batches) // 2
            prefix = (kind, rows, catalog, batches[:cut])
            for fn in (trial.optimized, trial.strong, trial.direct):
                require(fn(prefix) == answers[:cut + 1], "prefix consistency")
            print(seed, name, len(rows), "rows,", len(catalog), "sources,",
                  sum(map(len, batches)), "writes,", len(answers), "complete replies")
        variations(seed)
        require(cases == trial.cases(seed), "regeneration")
        for name in reversed(cases):
            require(trial.optimized(cases[name]) == previous[name], "independent replay")
    print("All ordered replies, boundaries, types, sizes and replay checks passed.")


if __name__ == "__main__":
    main()
