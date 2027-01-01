"""Compare all four implementations with independent small answers."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[3]), str(HERE.parent)]
from release037.loops import accelerate, loop_method
from release037.accelerator import Accelerator
from release036.loops import accelerate as prior, loop_method as previous

NAMES = tuple("D G R V AA AE AM AN AS AY BD BH BJ BO BP BQ BT BU BW BY CI CJ CO CR".split())
SEEDS = (57530111, 710921923)
LENGTHS = (64, 100000)


def load(name):
    app = HERE / "applications" / name / "workload.py"
    specialist = HERE / "specialists" / name / "specialist.py"
    return (runpy.run_path(str(app)), runpy.run_path(str(specialist))["total"],
            sha256(app.read_bytes() + b"\0" + specialist.read_bytes()).hexdigest())


def encode(args):
    return json.dumps(args, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def prepare(app, seed, length):
    args = app["generate"](seed, length)
    assert type(args) is tuple
    raw = encode(args)
    assert len(raw) <= 4 << 20
    assert tuple(json.loads(raw)) == args
    return args, raw


def check():
    total = 0
    for index, name in enumerate(NAMES):
        app, specialist, _ = load(name)
        fn = app["total"]
        fast, old = accelerate(fn), prior(fn)
        engine = Accelerator(verify=True)
        routes = []
        for seed in (0, 7, 219, 17033 + index, *SEEDS):
            for n in (0, 1, 7, 64, 2000, 100000):
                if n > 64 and seed not in SEEDS:
                    continue
                args, raw = prepare(app, seed, n)
                assert encode(app["generate"](seed, n)) == raw
                ordinary = fn(*args)
                assert type(ordinary) is int and encode(args) == raw, (name, seed, n)
                for f in ([app["check"]] if n <= 64 else []) + [fast, old, specialist]:
                    result = f(*args)
                    assert type(result) is int and result == ordinary and encode(args) == raw, (
                        name, seed, n, f.__name__, result, ordinary)
                if seed in SEEDS and n in LENGTHS:
                    assert engine.run_loop(fn, *args) == ordinary and encode(args) == raw, (name, seed, n)
                if n == 100000:
                    routes.append((previous(old, *args), loop_method(fast, *args)))
                total += 1
        print(name, *routes, flush=True)
    print("Verified", total, "workloads")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    check()
