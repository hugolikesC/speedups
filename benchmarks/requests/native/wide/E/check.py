"""Run python3 -B -bb check.py PATH_TO_EXTENSION on GIL-enabled CPython."""

import gc
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
from weakref import ref


N = 4097
JOIN, TOTAL, CONSTANT = 2 * N, 2 * N + 1, 2 * N + 2


def verify(got, expected):
    if type(got) is not tuple or len(got) != len(expected):
        raise AssertionError("wrong tuple type or size")
    for i, (a, b) in enumerate(zip(got, expected)):
        if type(a) is not type(b) or a != b:
            raise AssertionError(f"answer {i} was {a!r}, expected {b!r}")


def reject(error, method, *args):
    try:
        method(*args)
    except error:
        return
    raise AssertionError(f"missing {error.__name__}")


class Routes:
    __hash__ = None

    def __call__(self, q, read, ask):
        if q < N:
            return read(q)
        if q < JOIN:
            return ask((q - N + read(N)) % N)
        if q == JOIN:
            return repr((ask(N), read(read(N)), ask(0), ask(N), read(N - 1)))
        if q == TOTAL:
            return sum(ask(N + i) is None for i in range(N))
        return None


def wide(make):
    initial = (None,) * N + (0,)
    fn = Routes()
    writer = make(initial, CONSTANT + 1, fn)
    other = make(initial, CONSTANT + 1, fn)
    state, edits, held = list(initial), {}, []

    def frame(updates, requests=()):
        edits.update(updates)
        for i, value in updates.items():
            state[i] = value
        actual = writer.apply(edits, requests)
        if repr(edits) != repr(updates):
            raise AssertionError("mutated edits")
        edits.clear()
        expected = ()
        if requests:
            # Independently materialize the two banks and the aggregate answers.
            values, offset = state[:N], state[N]
            shifted = values[offset:] + values[:offset]
            v = shifted[0]
            summary = repr((v, v, values[0], v, values[-1]))
            table = values + shifted + [summary, sum(x is None for x in values), None]
            expected = tuple(table[q] for q in requests)
        verify(actual, expected)
        held.append((actual, expected))

    roots = (JOIN, N, TOTAL, CONSTANT, JOIN - 1, N - 1, 0, JOIN)
    frame({}, roots)
    frame({N: N - 1}, (N, JOIN))  # Same value, changed branch.
    frame({N - 1: b"text"})
    frame({}, roots[::-1])
    frame({N - 1: "text"}, (N, N, JOIN))
    for i in range(40):
        frame({i * 97: i, N: i % 3})
    frame({N: 1024, 1024: -10**18, 2048: 10**18}, roots)
    pool = (b"", "", None, 0, b"x", "x", "\ud800")
    frame({i: pool[i % len(pool)] for i in range(N)}, roots)
    frame({N: 4095, 4095: None})
    frame({}, (CONSTANT, JOIN, TOTAL))
    frame({}, tuple(range(JOIN - 1, N - 1, -1)))
    writer.clear()
    frame({}, roots)
    verify(other.apply({}, (N, TOTAL, CONSTANT)), (None, N, None))
    for actual, expected in held:
        verify(actual, expected)


def depth(make):
    def chain(q, read, ask):
        if q == 0 or (q == 12 and read(1)):
            return read(0)
        return ask(q - 1)

    writer = make((7, 0), 25, chain)
    verify(writer.apply({}, (23,)), (7,))
    reject(ValueError, writer.apply, {}, (24,))  # Cached child already spans 24.
    verify(writer.apply({1: 1}, (24, 12)), (7, 7))
    reject(ValueError, writer.apply, {0: 8, 1: 0}, (23, 24))
    verify(writer.apply({}, (23, 0)), (8, 8))

    def constant(q, read, ask):
        return ask(q - 1) if q else b"ok"

    writer = make((), 25, constant)
    verify(writer.apply({}, (23, 0)), (b"ok", b"ok"))
    reject(ValueError, writer.apply, {}, (24,))  # Input-free children still count.


class Faults:
    def __call__(self, q, read, ask):
        if q != 1:
            return read(0)
        mode = ask(0)
        if mode == 1:
            return True
        if mode == 2:
            return 10**18 + 1
        if mode == 3:
            return read(1)
        if mode == 4:
            return ask(2)
        if mode == 5:
            return read(False)
        if mode == 6:
            return self.writer.clear()
        if mode == 7:
            return self.writer.apply({}, ())
        if mode == 8:
            raise ArithmeticError("synthetic failure")
        return mode


def recovery(make):
    fn = Faults()
    reject(TypeError, make, (True,), 3, fn)
    reject(ValueError, make, (), -1, fn)
    reject(TypeError, make, (), 1, None)
    writer = fn.writer = make((0,), 3, fn)
    for error, edits, requests in ((TypeError, {0: True}, ()),
                                   (ValueError, {0: -10**18 - 1}, ()),
                                   (IndexError, {0: 9, 1: 0}, ()),
                                   (TypeError, {0: 9}, (0, False)),
                                   (IndexError, {0: 9}, (1, 3))):
        reject(error, writer.apply, edits, requests)
        verify(writer.apply({}, (1, 0)), (0, 0))
    errors = (TypeError, ValueError, IndexError, ValueError, TypeError,
              RuntimeError, RuntimeError, ArithmeticError)
    for mode, error in enumerate(errors, 1):
        reject(error, writer.apply, {0: mode}, (2, 1))
        verify(writer.apply({}, (0,)), (mode,))
        verify(writer.apply({0: 0}, (1,)), (0,))
    witness = ref(fn)
    del writer, fn
    gc.collect()
    if witness() is not None:
        raise AssertionError("uncollected callback cycle")


def interrupted(make):
    # Both active levels read the same inputs, with enough distinct reads
    # to grow the edge buffers. An interruption leaves a completed child.
    def compute(q, read, ask):
        total = sum(read(i) for i in range(64)) + read(0)
        if q == 0:
            return total
        total += ask(0) + ask(0)
        if read(64):
            raise KeyboardInterrupt
        return total

    writer = make((0,) * 65, 2, compute)
    saved = writer.apply({0: 1}, (1, 0))
    verify(saved, (6, 2))
    reject(KeyboardInterrupt, writer.apply, {0: 2, 63: 3, 64: 1}, (1,))
    verify(writer.apply({64: 0}, (1, 0)), (21, 7))
    verify(writer.apply({63: 5}, (0, 1)), (9, 27))
    verify(saved, (6, 2))


def lifetime(make):
    payload = b"x" * N
    before = sys.getrefcount(payload)
    fn = Routes()
    witness = ref(fn)
    writer = make((payload,), 1, fn)
    verify(writer.apply({}, (0,)), (payload,))
    verify(writer.apply({0: None}, ()), ())
    writer.clear()
    if sys.getrefcount(payload) != before:
        raise AssertionError("clear retained a replaced value")
    del writer, fn
    if witness() is not None:
        raise AssertionError("ordinary use left a callback cycle")


def check(path):
    spec = spec_from_file_location("_fastqueries", Path(path).resolve(strict=True))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    make = module.make
    verify(make((), 0, Routes()).apply({}, ()), ())
    verify(make((), 1, lambda q, r, a: b"fixed").apply({}, (0, 0)), (b"fixed", b"fixed"))
    wide(make)
    depth(make)
    recovery(make)
    interrupted(make)
    lifetime(make)
    print("Wide branches, ordered answers, depth, recovery and cleanup passed.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -B -bb check.py PATH_TO_EXTENSION")
    check(sys.argv[1])
