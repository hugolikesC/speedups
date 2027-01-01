"""Check every policy choice and all huge accepted inputs against separate code."""
from collections import Counter
from copy import deepcopy
from functools import partial
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ROOT = BASE.parents[2]
sys.path[:0] = [str(ROOT), str(BASE)]
from release039.loops import accelerate, loop_method
from release039 import _loop_plan
from release039.accelerator import Accelerator


NAMES = tuple("D G R V AA AE AM AN AS AY BD BH BJ BO BP BQ BT BU BW BY CI CJ CO CR".split())
SECTIONS = ("applications", "fresh")
KINDS = ("counters", "packs", "clocks", "changes", "serials", "capacity")
SEEDS = (61297877, 97220013)


def load(group, key, name="workload"):
    assert group in (*SECTIONS, "cases", "review") and key in NAMES
    return runpy.run_path(str(HERE / group / key / (name + ".py")))


def arguments(app, seed, n):
    args = app["generate"](seed, n)
    assert type(args) is tuple
    raw = json.dumps(args, separators=(",", ":"), allow_nan=False)
    assert len(raw) <= 4 << 20 and tuple(json.loads(raw)) == args
    return args


def typed(value):
    t=type(value)
    if t is dict:
        value=[(typed(k),typed(v)) for k,v in value.items()]
    elif t in (list,tuple):
        value=[typed(v) for v in value]
    elif t is float:
        value=value.hex()
    return t,value


def capture(fn,args,kw):
    args,kw=deepcopy((args,kw))
    try:
        result=("value",typed(fn(*args,**kw)))
    except Exception as exc:
        result=("error",type(exc))
    return result,typed(args),typed(kw)


def compatibility(group="cases"):
    counts = Counter()
    engine = Accelerator(verify=True)
    original = _loop_plan._SMALL
    try:
        for cutoff in (original, 0):
            _loop_plan._SMALL = cutoff
            for key in NAMES:
                examples = list(load(group, key, "cases")["cases"]())
                assert 12 <= len(examples) <= 22, (key, len(examples))
                wrappers = {}
                for index, (fn, args, kw) in enumerate(examples):
                    if fn not in wrappers:
                        wrappers[fn] = accelerate(fn)
                    expected = capture(fn, args, kw)
                    actual = capture(wrappers[fn], args, kw)
                    checked = capture(partial(engine.run_loop, fn), args, kw)
                    assert actual == checked == expected, (key, index, fn.__name__, actual, checked, expected)
                    kind = loop_method(wrappers[fn], *args, **kw)
                    counts["calls" if cutoff else "no_cutoff"] += 1
                    if kind != "original":
                        counts["shortcuts" if cutoff else "exercised"] += 1
                    if cutoff and expected[0][0] == "error":
                        counts["exceptions"] += 1
    finally:
        _loop_plan._SMALL = original
    print(group, dict(counts), flush=True)
    return dict(counts)


def applications(group):
    engine = Accelerator(verify=True)
    counts = Counter()
    for i, key in enumerate(NAMES):
        app = load(group, key)
        fn = app["total"]
        fast = accelerate(fn)
        reference = load(group, key, "specialist")["total"]
        for seed in (0, 31, 13791, *SEEDS):
            for n in (0, 1, 3, 8, 63, 384, 385, 777, 1999, 10**12 + 17, 10**15):
                args = arguments(app, seed + i, n)
                saved = deepcopy(args)
                kind = loop_method(fast, *args)
                want = reference(*args)
                assert type(want) is int and args == saved, (group, key, seed, n)
                if n <= 1999:
                    ordinary, small = fn(*args), app["check"](*args)
                    assert type(ordinary) is type(small) is int and ordinary == small == want, (
                        group, key, seed, n, want, ordinary, small)
                    counts["small"] += 1
                elif kind == "original":
                    counts["huge_declined"] += 1
                    continue
                else:
                    counts["huge"] += 1
                if kind != "original":
                    assert kind == KINDS[i // 4], (group, key, kind)
                    counts[kind] += 1
                actual, checked = fast(*args), engine.run_loop(fn, *args)
                assert type(actual) is type(checked) is int and want == actual == checked, (
                    group, key, seed, n, want, actual, checked)
                assert args == saved
    print(group, dict(counts), flush=True)
    return dict(counts)


def evaluate_fresh(group):
    engine = Accelerator(verify=True)
    for seed in SEEDS:
        counts = Counter()
        for i, key in enumerate(NAMES):
            app = load("fresh", key) if group == "fresh" else runpy.run_path(
                str(BASE / "field" / "applications" / key / "workload.py"))
            fn = app["total"]
            fast = accelerate(fn)
            for n in (0, 1, 7, 64, 2000, 100000):
                args = arguments(app, seed, n)
                raw = json.dumps(args)
                expected = fn(*args)
                assert type(expected) is int and json.dumps(args) == raw
                if n <= 64:
                    assert app["check"](*args) == expected and json.dumps(args) == raw
                actual = fast(*args)
                assert type(actual) is int and actual == expected and json.dumps(args) == raw, (group,key,n)
                assert engine.run_loop(fn,*args) == actual and json.dumps(args) == raw
                if n == 100000:
                    counts[loop_method(fast,*args)] += 1
        print(group, seed, dict(counts), flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    compatibility()
    compatibility("review")
    applications("applications")
    for section in ("field", "fresh"):
        evaluate_fresh(section)
