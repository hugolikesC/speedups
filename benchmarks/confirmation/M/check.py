"""Standalone contract checks and optional public training measurements."""

import argparse
from itertools import chain, repeat
from pathlib import Path
from random import Random
from runpy import run_path
import sys

import candidate


class _Meta(type):
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("metaclass comparison")


class _Opaque(str, metaclass=_Meta):
    def __new__(cls, code):
        x = str.__new__(cls, "same text")
        x.code = code
        return x

    def __eq__(self, other):
        raise AssertionError("untrusted key comparison")

    def __hash__(self):
        raise AssertionError("untrusted hash")


def _clock(delays):
    now = 0
    for delay in chain(delays, repeat(100)):
        yield now
        now += delay
        yield now


def _test(keys, tags, delays, project=False, error=None):
    rows = [[x, i] for i, x in enumerate(keys)] if project else keys[:]
    saved = tuple(rows)
    first, label = {}, {}
    for i, (row, tag) in enumerate(zip(rows, tags)):
        first.setdefault(tag, i)
        assert label.setdefault(id(row), tag) == tag
    events = []
    failed = False

    def key(x):
        assert not failed
        return x[0]

    def answer(tag):
        return None if tag == 0 else ("answer", tag)

    def observe(row):
        nonlocal failed
        assert not failed
        tag = label[id(row)]
        events.append(row)
        if error is not None and tag == -1:
            failed = True
            raise error
        return answer(tag)

    real = candidate.clock
    if delays is not None:
        candidate.clock = _clock(delays).__next__
    try:
        result = candidate.run(observe, rows, key if project else None)
    except Exception as caught:
        assert failed and caught is error
        stop = first[-1] + 1
        assert events[-1] is saved[stop - 1]
    else:
        assert error is None
        assert type(result) is tuple and len(result) == 2
        values, calls = result
        assert type(values) is list and values == list(map(answer, tags))
        assert type(calls) is int and calls == len(events)
        stop = len(rows)
    finally:
        candidate.clock = real
    assert len(rows) == len(saved) and all(a is b for a, b in zip(saved, rows))
    if project:
        assert all(row[0] is keys[i] and row[1] == i for i, row in enumerate(rows))
    # Match observed arguments to increasing original positions. Every
    # position skipped this way must have a preceding witness of its tag.
    j = 0
    for i in range(stop):
        if j < len(events) and events[j] is saved[i]:
            j += 1
        else:
            assert first[tags[i]] < i
    assert j == len(events)
    return len(events)


def validate():
    if not __debug__:
        raise RuntimeError("checks require assertions")
    count = 0
    rng = Random(1271)
    delays = (None, (0,), (400, 700), (300, 6400), (3000,),
              (3000, 900000), (3000, 100, 900000))
    tags = [rng.randrange(19) for _ in range(323)]
    forms = (
        lambda k: k,
        lambda k: k * sys.hash_info.modulus,
        lambda k: (1 << 9100) + (k << 230),
        lambda k: -(1 << 5100) - k,
        lambda k: "prefix" + str(k) + "z" * 1300,
        lambda k: bytes([k]) + b"x" * 1200,
        lambda k: f"row-{k}",
        lambda k: (k, "s", b"b"),
        lambda k: (k, ((k, 0), (1, 1))),
        lambda k: ((1, 1), (k, 2)) * 6,
        lambda k: (k % 2, k) * 7 if k else (k,),
        lambda k: _Opaque(k),
        lambda k: (1, 2, _Opaque(k)),
        lambda k: (k % 2, _Opaque(k)) * 6,
    )
    for transform in forms:
        keys = [transform(t) for t in tags]
        for d in delays:
            for projected in (False, True):
                _test(keys, tags, d, projected)
                count += 1

    # An opaque element may arrive after a completely ordinary pilot.
    late = [0] * 272 + [1, 2, 1]
    for transform in (lambda x: x, lambda x: (1, x), lambda x: ((1, x),) * 10,
                      lambda x: (1, (1, (1, x))), lambda x: (1, x) * 9):
        rows = [transform(0 if k == 0 else _Opaque(k)) for k in late]
        _test(rows, late, (3000,))
        count += 1

    for n in (0, 1, 31, 32, 79, 80, 127, 128, 255, 256, 257, 4095, 4096, 4097, 8531):
        tags = [i % 8 for i in range(n)]
        for d in ((3000,), (400, 6400), (3000, 900000)):
            for project in (False, True):
                _test([(x,) for x in tags], tags, d, project)
                count += 1
    for fail in (0, 1, 11, 12, 13, 17, 67, 255, 256, 511, 4096, 4150):
        tags = [i % 7 for i in range(fail)] + [-1, 17, -1] * 40
        for transform in (str, lambda k: (k,), lambda k: (k,) * 12,
                          lambda k: str(k) + "x" * 1200):
            for problem in (ValueError("cutoff"), StopIteration("cutoff")):
                _test([transform(x) for x in tags], tags, (3000,), fail % 2, problem)
                count += 1

    # Positive checks prevent a direct-only implementation passing by accident.
    tags = list(range(7)) * 32
    for transform in (str, lambda k: k, lambda k: str(k) * 1300, lambda k: (k, k)):
        assert _test([transform(t) for t in tags], tags, (3000,)) == 7
        count += 1
    # Exercise aliases inside a non-minimal detected period, tag
    # collisions, and the transition from direct probes to indexed work.
    block = [rng.randrange(8) for _ in range(353)]
    for transform in (lambda k: f"word{k}",
                      lambda k: (1, k) * 7,
                      lambda k: "a" * 1100 + str(k) + "z" * 80,
                      lambda k: ((1, 2), (3, k)) * 7):
        tags = block * 2
        assert _test([transform(t) for t in tags], tags, (3000,)) == len(set(block))
        count += 1
    return count


def frames():
    """Generated local previews. Each complete frame is the reuse key."""
    rng = Random(782963)
    # 8 KiB per record including a status byte and frame number.
    bank = [i.to_bytes(3, "big") + rng.randbytes(8188) for i in range(320)]

    def preview(row):
        if not row[0]:
            return int.from_bytes(row[1:4], "big")
        bins = [0] * 16
        for value in row[4:132]:
            bins[value >> 4] += 1
        return tuple(bins)

    for mode in ("expensive-repeats", "cheap-repeats", "unique"):
        data = []
        for i in range(len(bank)):
            shared = i % 4 != 3 and mode != "unique"
            index = i % 13 if shared else (13 + i // 4 if mode != "unique" else i)
            expensive = (shared if mode == "expensive-repeats" else not shared)
            data.append(bytes([expensive]) + bank[index])

        def make(data=data):
            return [memoryview(row).tobytes() for row in data]

        yield mode, preview, make, None


def training(root):
    sys.path.insert(0, str(root))
    import compare

    methods = dict(compare.FIXED)
    for label in ("E", "F"):
        methods[label] = compare.load(root / label / "candidate.py").run
    methods["candidate"] = candidate.run
    for seed in compare.SEEDS:
        rng = Random(seed)
        rows = [compare.measure(case, methods, rng)
                for group in "IJKLMNOPQ"
                for case in compare.load(root / group / "cases.py").cases(seed)]
        summary = compare.summarize(rows, ["E", "F", "candidate"])
        print(seed, "geomean vs best fixed, vs direct, worst vs direct")
        for label, result in summary["policies"].items():
            print(label, *(round(result[k], 5) for k in
                  ("vs_best_geomean", "vs_direct_geomean", "vs_direct_worst")))
        print("Median microseconds in order", *methods)
        for row in summary["cases"]:
            print(row["case"], *(round(row["ns"][k] / 1000, 2) for k in methods))
    rng = Random(583)
    rows = [compare.measure(case, methods, rng) for case in frames()]
    summary = compare.summarize(rows, ["E", "F", "candidate"])
    print("Separate frame controls, median microseconds in order", *methods)
    for row in summary["cases"]:
        print(row["case"], *(round(row["ns"][k] / 1000, 2) for k in methods))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--universal", type=Path, help="public benchmarks/universal directory")
    parser.add_argument("--measure", action="store_true", help="also run both public training seeds")
    args = parser.parse_args()
    if args.measure and not args.universal:
        parser.error("--measure needs --universal")
    print(sys.version.split()[0], validate(), "local checks passed")
    if args.universal:
        root = args.universal.resolve()
        audit = run_path(str(root / "S" / "check.py"))["audit"]
        print("public audit", audit(candidate.run))
        if args.measure:
            training(root)


if __name__ == "__main__":
    main()
