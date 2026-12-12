"""Build the local checked control and exercise its public interface."""
from __future__ import annotations

import argparse
import gc
import importlib.util
from pathlib import Path
import runpy
import sys
import tempfile
import weakref

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import build


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def reject(error, fn, *args):
    try:
        fn(*args)
    except error:
        return
    raise AssertionError(("missing exception", error.__name__))


class SubInt(int):
    def __index__(self):
        raise AssertionError("unexpected index conversion")

    def __eq__(self, other):
        raise AssertionError("unexpected equality test")

    __hash__ = int.__hash__


def legal(q, read, ask):
    return ask(q=0) if q else read(i=0)


def atomic(make):
    for count in (-1, -2**4000):
        reject(ValueError, make, (), count, legal)
    for count in (True, SubInt(1), 1.0):
        reject(TypeError, make, (), count, legal)
    reject(OverflowError, make, (), 2**4000, legal)
    reject(TypeError, make, [], 0, legal)
    reject(TypeError, make, (0,), 2, 3)
    require(make((), 0, legal).apply({}, ()) == (), "empty")

    seen = []

    def fn(q, read, ask):
        seen.append(q)
        return legal(q, read, ask)

    x = bytes(range(256)) * 8
    engine = make(initial=(x, None), count=2, compute=fn)
    prior = engine.apply(edits={}, requests=(1, 1, 0))
    require(prior == (x, x, x) and seen == [1, 0], "shared calls")
    for i in (False, SubInt(0), 0.0, -1, 2, 2**4000, -2**4000):
        error = IndexError if type(i) is int else TypeError
        reject(error, engine.apply, {0: 1}, (1, i))
        reject(error, engine.apply, {i: 1}, ())
        for method in ("read", "ask"):
            def bad(q, read, ask):
                return (read if method == "read" else ask)(i)
            reject(error, make((0, 1), 2, bad).apply, {}, (1,))
    for v in (False, SubInt(0), [], {}, 0.5, 10**18+1, -10**18-1, 2**65536):
        error = ValueError if type(v) is int else TypeError
        reject(error, make, (v,), 1, fn)
        reject(error, engine.apply, {0: 1, 1: v}, ())
        reject(error, make((), 1, lambda *args: v).apply, {}, (0,))
    require(engine.apply({0: bytes(bytearray(x))}, (1,)) == (x,), "retained value")
    require(seen == [1, 0], "invalid or equal edit flushed memo")
    engine.apply({1: "unused"}, ())
    require(engine.apply({}, (1,)) == (x,) and seen == [1, 0] * 2, "global flush")
    engine.apply({0: "text"}, ())
    engine.clear()
    require(engine.apply({}, (1,)) == ("text",), "clear lost state")
    require(engine.apply({0: b"text"}, (1,)) == (b"text",), "strict scalar kind")
    require(prior == (x, x, x), "modified old answers")


def boundaries(make):
    def chain(q, read, ask):
        if not q:
            return 0
        longest = ask(q - 1)
        ask(0)  # The last child can be much shallower than the first.
        return 1 + longest

    engine = make((), 25, chain)
    for prefix in (23, 17, 0):
        require(engine.apply({}, (prefix,)) == (prefix,), "prefix")
        reject(ValueError, engine.apply, {}, (24,))
    reject(ValueError, engine.apply, {}, (24,))
    require(engine.apply({}, (23,)) == (23,), "depth recovery")
    for target in (1, 2):
        reject(ValueError, make((), 3, lambda q, read, ask: ask(target)).apply, {}, (1,))

    # Exercise both inline and heap-sized batch buffers.
    for width in (31, 32, 33, 127, 128, 129, 8192):
        trial = make((None,) * width, width, lambda q, read, ask: read(q))
        ids = tuple(reversed(range(width)))
        edits = {i: i for i in ids}
        reject(IndexError, trial.apply, edits, ids + (width,))
        require(trial.apply({}, ids) == (None,) * width, "partial batch")
        require(trial.apply(edits, ids) == ids, "wide output")
        edits.clear()
        require(trial.apply({}, ids) == ids, "edits mapping retained")


def recovery(make):
    history = []

    def program(q, read, ask):
        history.append(q)
        if q == 0:
            return read(0)
        if q == 1:
            raise StopIteration
        if q == 2:
            engine.clear()
        if q == 3:
            engine.apply({}, ())
        if q == 4:
            try:
                ask(1)
            except StopIteration:
                return 0
        if q == 5:
            try:
                read(-1)
            except IndexError:
                return 0
        raise AssertionError("unexpected question")

    engine = make((0,), 6, program)
    for q in range(1, 6):
        error = StopIteration if q == 1 else RuntimeError
        history.clear()
        reject(error, engine.apply, {0: q}, (0, q, 0))
        require(engine.apply({}, (0,)) == (q,), "commit lost")
        require(history.count(0) == 2, "partial memo survived failure")


def ownership(make):
    captured = []

    class Fn:
        def __call__(self, q, read, ask):
            captured.extend((read, ask))
            return read(0)

    fn = Fn()
    engine = make((10**18,), 1, fn)
    refs = (weakref.ref(engine), weakref.ref(fn))
    engine.apply({}, (0,))
    for cb in captured:
        reject(RuntimeError, cb, 0)
    del fn, engine
    require(all(marker() is None for marker in refs), "engine kept alive by callback")
    for cb in captured:
        reject(RuntimeError, cb, 0)

    # Deliberately introduce a Python-side cycle and verify C GC traversal.
    fn = Fn()
    fn.engine = make((None,), 1, fn)
    marker = weakref.ref(fn)
    del fn
    gc.collect()
    require(marker() is None, "callback cycle was invisible")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--requests", type=Path, help="trusted public requests benchmark directory")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as td:
        path = build(td)
        spec = importlib.util.spec_from_file_location("_fastqueries", path)
        native = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(native)
        make = native.make
        atomic(make)
        boundaries(make)
        recovery(make)
        enabled = gc.isenabled()
        gc.disable()
        try:
            ownership(make)
        finally:
            if enabled:
                gc.enable()
        print("Checked types, atomic edits, depth, exceptions, cache and ownership.")
        if args.requests:
            audit = runpy.run_path(str(args.requests / "G" / "audit.py"))
            review = runpy.run_path(str(args.requests / "verification" / "review.py"))
            print("G frames", audit["exercise"](make))
            require(audit["release_probe"](make), "G callback retained")
            print("Review frames and answers", *review["check"](make))


if __name__ == "__main__":
    main()
