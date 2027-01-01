"""Synthetic additions to the four-family packet study, with independent checks."""
from argparse import ArgumentParser
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(ROOT), str(HERE.parents[1] / "rounded")]
from speedups.accelerator import Accelerator
import model

NAMES = tuple(model.NAMES)
KINDS = ("sum", "ranges", "step", "walk", "curve", "rounded")
OLD = HERE.parent / "packets"


def load(path):
    spec = spec_from_file_location("local_example", path)
    value = module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def added(key):
    return load(HERE / "extra" / key / "extra.py")


def expert(key):
    return load(HERE / "specialists" / key / "combined.py")


def check():
    if not __debug__:
        raise RuntimeError("enable assertions")
    engine = Accelerator(verify=True)
    tests = 0
    for i, key in enumerate(NAMES):
        app, solver = added(key), expert(key)
        test = load(HERE / "checks" / key / "check.py")
        test.check(app, solver)
        for seed in (0, 1, 7, 53481+i, 2**63-1):
            for n in (0, 1, 8, 71, 521, 200000, 10**9, 10**15):
                for kind, method in (("curve", engine.piecewise_sum), ("rounded", engine.rounded_sum)):
                    generate = getattr(app, kind)
                    data = generate(seed, n)
                    assert type(data) is tuple and data[0] == n and data == generate(seed, n)
                    answer = method(*data)
                    wanted = getattr(solver, "solve_"+kind)(data)
                    assert type(wanted) is int and answer == wanted, (key, kind, n, seed, answer, wanted)
                    if n <= 521:
                        assert getattr(app, kind+"_direct")(seed, n) == wanted
                    tests += 1
    print("Verified", tests, "added calculations and all 24 application checks")


def pack(v):
    return json.dumps(v, sort_keys=True, separators=(",", ":")).encode("ascii") + b"\n"


def mixed(key, seed, count, large=False):
    assert 1 <= count <= 128 and key in NAMES
    original = load(OLD / "new" / key / "workload.py")
    extra = added(key)
    rng = Random(seed+7352)
    jobs = list(original.generate(seed, (count+5)//6*4))
    combined = []
    for start in range(0, len(jobs), 4):
        entries = jobs[start:start+4]
        for kind in ("curve", "rounded"):
            n = rng.choice((200000, 10**9, 10**15)) if large else rng.randrange(1, 128)
            data = getattr(extra, kind)(rng.randrange(2**31), n)
            entries.append((kind, "", data))
        rng.shuffle(entries)
        combined.extend(entries)
    return tuple(combined[:count])


def expected(key, jobs):
    control = load(OLD / "specialists" / key / "specialist.py")
    suffix = expert(key)
    originals = tuple(v for v in jobs if v[0] in KINDS[:4])
    old = iter(control.solve(originals) if originals else ())
    result = []
    for kind, text, payload in jobs:
        if kind == "curve":
            result.append(suffix.solve_curve(payload))
        elif kind == "rounded":
            result.append(suffix.solve_rounded(payload))
        else:
            result.append(next(old))
    assert next(old, None) is None
    return tuple(result)


def verified(key, seed, count, large):
    engine = Accelerator(verify=True)
    jobs = mixed(key, seed, count, large)
    labels = {v[0] for v in jobs}
    assert len(jobs) == count and (count < 6 or labels == set(KINDS))
    answer = expected(key, jobs)
    before = b"".join(map(pack, jobs))
    packet = load(OLD / "child.py")
    for row, want in zip(jobs, answer, strict=True):
        kind, expr, data = row
        if kind == "curve":
            got = engine.piecewise_sum(*data)
        elif kind == "rounded":
            got = engine.rounded_sum(*data)
        else:
            got = packet.calculate(engine, kind, expr, data)
        assert pack(got) == pack(want), (key, seed, kind, want, got)
    assert before == b"".join(map(pack, jobs))
    return jobs, answer


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("--mixed", action="store_true")
    if p.parse_args().mixed:
        for j, name in enumerate(NAMES):
            for count in (1, 6, 32, 128):
                for big in (False, True):
                    verified(name, 238177+j, count, big)
        print("Verified 192 packets")
    else:
        check()
