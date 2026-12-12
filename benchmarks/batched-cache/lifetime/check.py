"""Check functional behavior separately from CPython object lifetimes."""
from argparse import ArgumentParser
from importlib.util import module_from_spec, spec_from_file_location
from itertools import permutations, product
import json
from pathlib import Path

from audit import audit
from release import run as release


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def _boundary(order, row, k):
    """Scalar LRU on IDs only. Also predict the scratch miss sequence."""
    start = set(order)
    lru, scratch = [], []
    for q in row:
        if q not in start:
            scratch.append(q)
            start.add(q)
        if q in order:
            order.remove(q)
        else:
            lru.append(q)
            if len(order) == k:
                order.pop(0)
        order.append(q)
    return lru, scratch


def _streams():
    yield 1, []
    labels = ("", "雪", "x")
    for k in (1, 2, 3):
        for opening in permutations(labels, k):
            for size in range(5):
                for word in product(labels, repeat=size):
                    order = list(opening)
                    _boundary(order, word, k)
                    # After a silent list, probe every expected resident.
                    yield k, [list(opening), list(word), [], order, order[::-1]]
    for k in (16, 64):
        ids = [str(i) for i in range(3 * k)]
        tail = ids[-k:]
        yield k, [[], ids, tail, tail[:-1] * 3, ids[::-1], ids[:k], []]


def functional(name, run):
    values = {"": None, "雪": b"", "x": 0}
    values.update({str(i): ("", b"x", -1, 2**100, "word", None)[i % 6] for i in range(192)})
    cases = 0
    for k, batches in _streams():
        calls, buffer = [], []
        pending = False

        def source():
            nonlocal pending
            for row in batches:
                buffer[:] = row
                pending = True
                yield buffer
                require(not pending and buffer == row, "lookahead or changed input")

        def lookup(q):
            require(pending and type(q) is str, "call outside batch")
            calls.append(q)
            return values[q]

        stream = run(lookup, source(), k)
        order, retained, seen = [], [], {id(buffer)}
        for i, row in enumerate(batches):
            out = next(stream)
            require(pending and buffer == row, "wrong batch")
            pending = False
            lru, scratch = _boundary(order, row, k)
            expected = (row if name == "direct" else
                        lru if name in ("lru", "ordered") else scratch)
            require(calls == expected, (name, k, "unexpected evaluations", calls, expected))
            calls.clear()
            require(type(out) is list and id(out) not in seen, "not a fresh list")
            seen.add(id(out))
            require(len(out) == len(row) and
                    all(type(x) is type(values[q]) and x == values[q] for x, q in zip(out, row)),
                    "incorrect answer type or value")
            if i % 2 == 0:
                out.clear()
            retained.append((out, out.copy()))
        end = object()
        require(next(stream, end) is end and not calls, "extra work")
        require(all(out == copy for out, copy in retained), "previous list changed")
        cases += 1
    return cases


def physical(name, data):
    extra = name in ("ordered", "scratch")
    for scale in ("small", "wide"):
        for mode in ("drop", "clear"):
            item = data[scale + "_" + mode]
            require(item["same_objects"], "inconclusive copied results")
            require(item["extra_list_refs"] == int(extra), "unexpected output lifetime")
            retained = 0 if name == "direct" else item["capacity"]
            outside = item["ids"] - retained if extra and mode == "drop" else 0
            for phase in ("dropped", "collected", "at_next_pull"):
                require(item[phase] == {"distinct": retained + outside, "outside": outside},
                        (name, scale, mode, phase, item[phase]))
            require(item["after_empty"] == {"distinct": retained, "outside": 0}, "empty")
            for phase in ("exhausted", "after_drop_iterator"):
                require(item[phase] == {"distinct": 0, "outside": 0}, "end of iterator")
    for action, sample in data["owners"].items():
        require(all(sample["iterator_dropped"].values()), "retained caller owner")
        expected = action != "abandon"
        require(all(v == expected for v in sample["iterator_held"].values()), "owner lifetime")


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--controls", type=Path,
                     default=Path(__file__).resolve().parents[1] / "controls.py")
    cli.add_argument("--json", action="store_true", help="print the full evidence")
    args = cli.parse_args()
    spec = spec_from_file_location("batch_controls", args.controls.resolve())
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    methods = {key: module.CONTROLS[key] for key in ("direct", "lru", "ordered", "scratch")}
    methods["release"] = release
    report = {}
    for name, fn in methods.items():
        cases = functional(name, fn)
        data = audit(fn)
        physical(name, data)
        report[name] = dict(cases=cases, observations=data)
        if not args.json:
            wide = data["wide_drop"]
            print(name, cases, "streams,", wide["extra_list_refs"], "extra list refs,",
                  wide["dropped"]["outside"], "outside the last 16 after drop,",
                  data["wide_clear"]["dropped"]["outside"], "after clear")
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
