"""Independent correctness and exact invalidation checks for a trusted library."""

import argparse
from collections import Counter
import gc
from importlib.machinery import ExtensionFileLoader
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys
from weakref import ref


def equal(got, want):
    if type(got) is not tuple or len(got) != len(want):
        raise AssertionError("wrong type or length")
    for i, (x, y) in enumerate(zip(got, want)):
        if type(x) is not type(y) or x != y:
            raise AssertionError((i, x, y))


def reject(error, fn, *args):
    try:
        fn(*args)
    except error:
        return
    raise AssertionError(f"expected {error.__name__}")


def routed(make, sparse):
    # Two overlapping totals, a changing route and repeated direct reads.
    # Reallocation happens during the root miss with multiple ancestors live.
    n = 97
    gate, first = n, n + 1
    left, right, root = 2 * n + 1, 2 * n + 2, 2 * n + 3
    count = sys.maxsize if sparse else root + 1
    step = (1 << (34 if sys.maxsize > 2**40 else 14)) if sparse else 1
    ids = tuple(count - 1 - (root - q) * step for q in range(root + 1))
    logical = {key: q for q, key in enumerate(ids)}
    slots = [0, 15, 16, 31, 32, 1024, 2048, 65536] + list(range(40, 40 + n - 8))
    control = 16384
    state = [0] * 65537
    seen = []

    def compute(key, read, ask):
        q = logical[key]
        seen.append(q)
        if q < n:
            return read(i=slots[q])
        if q == gate:
            return read(control)
        if q < left:
            child = (ask(ids[gate]) + q - first) % n
            return ask(q=ids[child]) * 2 - ask(ids[child])
        if q == left:
            return sum(ask(ids[i]) for i in range(first, left - 3))
        if q == right:
            return sum(ask(ids[i]) for i in range(first + 7, left))
        return read(0) + ask(ids[left]) + ask(ids[right]) - read(0)

    engine = make(count=count, compute=compute, initial=tuple(state))
    memo = {}  # Prior transitive input sets. No reverse pointers or hashes of sets.

    def frame(edits, requests):
        dirty = {i for i, v in edits.items() if state[i] != v}
        for i, value in edits.items():
            state[i] = value
        for q in list(memo):
            if dirty & memo[q]:
                del memo[q]

        # Reconstruct every value and every path directly from the current inputs.
        shift = state[control]
        data = [state[i] for i in slots]
        shifted = data[shift:] + data[:shift]
        a, b = sum(shifted[:-3]), sum(shifted[7:])
        values = data + [shift] + shifted + [a, b, a + b]
        children = [()] * first + [(gate, (k + shift) % n) for k in range(n)]
        children += [range(first, left - 3), range(first + 7, left), (left, right)]
        deps = [{i} for i in slots] + [{control}]
        for q in range(first, root + 1):
            deps.append(set().union(*(deps[child] for child in children[q])))
        deps[root].add(0)
        expected_calls = set()
        pending = list(requests)
        while pending:
            q = pending.pop()
            if q not in memo:
                memo[q] = deps[q]
                expected_calls.add(q)
                pending.extend(children[q])
        seen.clear()
        got = engine.apply(edits, tuple(ids[q] for q in requests))
        equal(got, tuple(values[q] for q in requests))
        if Counter(seen) != Counter(expected_calls):
            raise AssertionError(("incorrect invalidation", seen, expected_calls))

    frame({}, (root, left, root))
    frame({4096: 1, 1: 3}, (root,))  # Folded bit and page neighbors are unrelated.
    frame({control: 1}, (first,))   # Same answer, different dependency.
    frame({0: 5}, (first,))
    frame({15: 7}, ())
    frame({}, (first, root))
    rng = Random(461079)
    for t in range(200):
        if t % 53 == 52:
            engine.clear()
            memo.clear()
        edits = {i: rng.randrange(-7, 8) for i in rng.sample(slots, (0, 1, 2, 8, n)[t % 5])}
        if t % 3 == 0:
            edits[control] = rng.randrange(n)
        req = tuple(rng.choices(range(root + 1), k=(0, 1, 31, 32, 33, 257)[t % 6]))
        frame(edits, req)


def bounds(make):
    def identity(q, read, ask):
        return read(0)

    reject(TypeError, make, (True,), 1, identity)
    reject(ValueError, make, (), -(1 << 200), identity)
    reject(OverflowError, make, (), sys.maxsize + 1, identity)
    empty = make((), 0, identity)
    equal(empty.apply({}, ()), ())
    reject(IndexError, empty.apply, {}, (0,))
    top = sys.maxsize - 1
    engine = make((None,), sys.maxsize, identity)
    for value in (None, 10**18, -10**18, b"x", "x", "\ud800", b"\0", None):
        roots = (0, top, 1 << 30, top) * 10
        equal(engine.apply({0: value}, roots), (value,) * len(roots))
        reject(IndexError, engine.apply, {0: 9}, roots + (top + 1,))
        reject(TypeError, engine.apply, {0: 9}, roots + (False,))
        reject(ValueError, engine.apply, {0: 10**18 + 1}, ())
        equal(engine.apply({}, (top,)), (value,))

    def chain(q, read, ask):
        if q == 0 or (q == 12 and read(1)):
            return read(0)
        return read(0) + ask(q - 1)

    engine = make((1, 0), 25, chain)
    equal(engine.apply({}, (23,)), (24,))
    reject(ValueError, engine.apply, {}, (24,))     # via cached child
    reject(ValueError, engine.apply, {0: 5}, (24,))  # from scratch
    equal(engine.apply({1: 1}, (24, 12)), (65, 5))
    reject(ValueError, engine.apply, {1: 0}, (23, 24))
    equal(engine.apply({}, (23, 0)), (120, 5))

    constant = make((), 25, lambda q, read, ask: ask(q - 1) if q else None)
    equal(constant.apply({}, (23,)), (None,))
    reject(ValueError, constant.apply, {}, (24,))  # Even edge-free answers have depth.


def recovery(make):
    class Stop(BaseException):
        pass

    class Program:
        def __call__(self, q, read, ask):
            if q < 160:
                return read(0)
            if q == 161:
                return ask(160)
            for i in range(160):
                ask(i)
            mode = read(1)
            if mode == 1:
                self.escaped = read, ask  # Deliberate misuse to test revocation.
                raise Stop
            if mode == 2:
                return self.engine.clear()
            if mode == 3:
                return self.engine.apply({}, ())
            if mode == 4:
                return ask(160)
            if mode == 5:
                return read(True)
            if mode == 6:
                return False
            if mode == 7:
                return 10**18 + 1
            if mode == 8:
                # Defensive probe outside the supported callback contract.
                try:
                    ask(-1)
                except IndexError:
                    pass
            if mode == 0:
                for stale in self.escaped:
                    reject(RuntimeError, stale, 0)
            return read(0)

    payload = bytes(range(256)) * 19
    baseline = sys.getrefcount(payload)
    fn = Program()
    e = fn.engine = make((None, 0), 162, fn)
    for mode, error in enumerate((Stop, RuntimeError, RuntimeError, ValueError,
                                  TypeError, TypeError, ValueError, RuntimeError), 1):
        reject(error, e.apply, {0: payload, 1: mode}, (0, 161, 1))
        if sys.getrefcount(payload) != baseline + 1:
            raise AssertionError("failed computation retained cached answers")
        held = e.apply({1: 0}, (161, 0, 161))
        e.clear()
        e.clear()
        equal(held, (payload,) * 3)
        del held
        equal(e.apply({}, (0,)), (payload,))  # Preexisting hit at the next failure.
    equal(e.apply({}, (161,)), (payload,))
    owner, engine = ref(fn), ref(e)
    del fn, e
    gc.collect()
    if owner() is not None or engine() is not None or sys.getrefcount(payload) != baseline:
        raise AssertionError("unreleased cycle or payload")


def check(make):
    routed(make, False)
    routed(make, True)
    bounds(make)
    recovery(make)
    print("Passed 412 answer and callback comparisons, limits, recovery and collection.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path)
    path = parser.parse_args().library.resolve(strict=True)
    spec = spec_from_file_location("_fastqueries", path)
    if spec is None or not isinstance(spec.loader, ExtensionFileLoader):
        parser.error("expected a trusted _fastqueries extension for this interpreter")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    check(module.make)
