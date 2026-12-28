"""Test the recorder on synthetic documents, fake nanoseconds and a temporary lock."""
import argparse
from collections import Counter
from contextlib import contextmanager, redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import count, permutations, product
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial as t
import tables


def schedules():
    for native in (False, True):
        for names in (t.history_methods(native), t.cut_methods(native)):
            warm, *rows = t.schedule("probe", names)
            assert set(warm) == set(names)
            repeats = len(rows) // len(names)
            assert repeats in (2, 4)
            for column in zip(*rows):
                assert Counter(column) == Counter(dict.fromkeys(names, repeats))
            seen = Counter(pair for row in rows for pair in zip(row, row[1:]))
            assert seen == Counter(dict.fromkeys(permutations(names, 2), repeats))


def small_history():
    raw = b"z a foo if item _id step while x7 9skip y\n" * 75
    docs = (raw, raw[:80] + b"B 4!" + raw[86:], raw, raw, b"", raw,
            b"!" + raw[1:-1] + b"?", b"x y z", raw + b"_id")
    answer = t.base.h.reference(docs)[t.base.JOB][1]["Direct"]
    names = sorted(set(t.base.h.NAME.findall(raw)))
    info = dict(ids=len(names), vocabulary=t.digest([w.hex() for w in names]),
                inputs=t.digest([d.hex() for d in docs]), answers=t.digest(answer),
                work=t.base.workload(docs))
    return info, docs, answer


def small_cases():
    for kind, profile in (("bytes", "identity"), ("Latin1", "insert"), ("BMP", "rewrite"),
                          ("wide", "delete"), ("mixed", "separated")):
        yield t.pairs.batch(kind, 151, profile, 3)


def online(native):
    original = t.words._gaps
    _, docs, expected = small_history()
    engines = t.engines(native)
    for method in t.history_methods(native is not None):
        def feed():
            for i, document in enumerate(docs):
                assert i <= permitted, "read ahead"
                yield document

        permitted = -1
        stream = t.run(method, engines, feed())
        replies = []
        for permitted in range(len(docs)):
            replies.append(next(stream))
        assert list(stream) == []
        del stream
        t.base.exact(replies, expected)
    assert t.words._gaps is original


def primitives(native):
    small = [bytes(a) for n in range(5) for a in product((0, 255), repeat=n)]
    for old, new in product(small, repeat=2):
        assert t.pairs.power(old, new) == t.pairs.scalar(old, new)
    for kind, profile in product(t.pairs.KINDS, t.pairs.PROFILES):
        if kind == "mixed" and profile in ("identity", "equal"):
            continue
        _, items, expected = t.pairs.batch(kind, 257, profile, 2)
        names = t.cut_methods(native is not None)
        t.cut_passes(t.schedule("s", names), native, items, expected, False)


def rejected(fn, *args):
    try:
        fn(*args)
    except (ValueError, FileExistsError):
        return
    raise AssertionError("accepted incorrect data")


def protocol(tmp, native):
    env = dict(python="3.13.0", hash_seed=t.base.HASH_SEED, os="mock", machine="test")

    @contextmanager
    def backend(active, supplied):
        if active:
            assert native is not None
            ver = "".join(env["python"].split(".")[:2])
            yield native, dict(kind="supplied", sha256=t.digest(ver), abi="cpython-" + ver + "-mock")
        else:
            yield None, None

    with (patch.object(t, "LOCK", tmp / "sources.json"),
          patch.object(t, "tick", count(0, 7).__next__),
          patch.object(t.base, "environment", lambda: dict(env)),
          patch.object(t, "backend", backend),
          patch.object(t, "reference", small_history),
          patch.object(t.pairs, "cases", small_cases), redirect_stdout(StringIO())):
        t.main(["--freeze"])
        args = [] if native else ["--python-only"]
        t.main(["--check", *args])
        files = []
        for env["python"] in ("3.13.0", "3.15.0"):
            path = tmp / (env["python"] + ".json")
            files.append(str(path))
            t.main(["--measure", "--out", str(path), *args])
            rejected(t.main, ["--measure", "--out", str(path), *args])
        t.main(["--verify", *files])
        t.main(["--replay", *files])
        records = [t.base.read(Path(path)) for path in files]
        with redirect_stdout(StringIO()) as out:
            tables.render(records)
        assert "Current and peel" in out.getvalue() and "Best/Python" in out.getvalue()
        data = records[0]
        assert all(p == [14, 7] for xs in data["jobs"]["history"]["ns"].values() for p in xs)
        pin = t.lock()
        jobs = t.conduct(native is not None)
        for i in range(9):
            bad = deepcopy(data)
            hist = bad["jobs"]["history"]
            k = bad["sequence"][-1]
            job = bad["jobs"][k]
            if i == 0:
                hist["order"][1].reverse()
            elif i == 1:
                hist["ns"]["Direct"][2] = [1, 2]
            elif i == 2:
                hist["input"]["work"]["WordRanking"]["patched"] = True
            elif i == 3:
                job["ns"]["Scalar"][0] = True
            elif i == 4:
                job["ns"]["Scalar"].pop()
            elif i == 5:
                job["input"]["answers"] = "bad"
            elif i == 6:
                bad["sequence"].reverse()
            elif i == 7:
                bad["manifest"] = "bad"
            else:
                bad["runtime"]["hash_seed"] = "0"
            rejected(t.validate, bad, pin, jobs)
        rejected(t.exact_cuts, ((True, 1, 1, 1),), ((1, 1, 1, 1),))
        raw = Path(files[0])
        raw.write_bytes(raw.read_bytes() + b"\n")
        rejected(t.base.read, raw)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--python-only", action="store_true")
    args = ap.parse_args()
    if not __debug__:
        ap.error("enable assertions")
    schedules()
    for active in ((False,) if args.python_only else (False, True)):
        with TemporaryDirectory() as d, t.backend(active, None) as (native, _):
            primitives(native)
            online(native)
            protocol(Path(d), native)
    print("passed synthetic boundary and stream checks, balanced orders, mock clocks and tamper probes")


if __name__ == "__main__":
    main()
