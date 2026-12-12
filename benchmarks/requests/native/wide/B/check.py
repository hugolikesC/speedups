"""Direct differential checks for changing transitive input dependencies."""

import argparse
from importlib.machinery import ExtensionFileLoader
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

_START = 63
_FAR = 9 * 1024 + _START


def _compute(q, read, ask):
    if q == 0:
        return read(_FAR + read(0))
    if q == 1:
        start, width = _START + read(0), read(1)
        return sum((i + 1) * read(start + i) for i in range(width))
    if q == 2:
        return ask(1) + ask(1) + read(3) + read(3)
    if q == 3:
        return ask(1) + ask(2)
    if q == 4:
        return read(2)
    if q == 5:
        return ask(3) if ask(4) else read(4)
    if q == 6:
        return f"{ask(0)!r}/{ask(5)!r}/{ask(0)!r}"
    if q == 7:
        return ask(0) if ask(4) else read(5)
    return None


def verify(make):
    """Return the number of frames compared to fresh recursive evaluation."""
    state = [0] * (_FAR + 4097)
    state[:6] = [0, 1, 1, 0, 0, None]
    for offset in (0, 1024, 4096):
        state[_FAR + offset] = None
    engine = make(tuple(state), 9, _compute)
    checked = 0

    def ask(q):
        return _compute(q, state.__getitem__, ask)

    def frame(edits, requests=()):
        nonlocal checked
        for k, value in edits.items():
            state[k] = value
        expected = tuple(ask(q) for q in requests)
        actual = engine.apply(edits, requests)
        if (type(actual) is not tuple or len(actual) != len(expected)
                or any(type(a) is not type(b) or a != b for a, b in zip(actual, expected))):
            raise AssertionError(f"incorrect result at frame {checked + 1}")
        checked += 1

    # Warm the child first. Two paths through the diamond then reuse it.
    frame({}, (1,))
    frame({}, (2, 3))
    frame({}, (6, 7))
    frame({0: 1024})
    frame({}, (6, 7))  # Equal answers now depend on another bank.
    frame({_START + 1024: 5}, (1,))
    frame({_FAR + 1024: b""})
    frame({}, (6, 3, 7, 5, 6))

    # Every growth adds zero-valued dependencies without changing the sum.
    # Edit only the last newly covered slot and refresh the child in isolation.
    base = _START + 4096
    frame({0: 4096, 1: 0}, (6, 7))
    for width in (1, 2, 63, 64, 65, 257, 1025, 4097, 1):
        tail = base + width - 1
        frame({1: width}, (1, 3, 6))
        frame({tail: 3}, (1,))
        frame({}, (6, 3, 5, 6))
        frame({tail: 0}, (6,))

    # Switch nested questions to equal direct inputs, then miss many frames.
    frame({2: 0}, (6, 7))
    frame({4: "direct", 5: b"direct"})
    for i in range(12):
        frame({_START + i: i + 1}, (8,) if i % 3 else ())
    frame({}, (7, 6, 5))

    # Several dirty indices share their low bits. Visit the banks out of order.
    frame({_START: 11, _START + 1024: 22, base: 33, 3: 4})
    frame({2: 1, 0: 1024}, (6, 7))
    frame({0: 0}, (3, 6, 2))
    frame({0: 4096}, (6, 5, 1))
    frame({base: -7, _START + 1024: 8, _START: 9}, (6, 7))
    frame({_START: 2, base: 40}, (6, 7))
    for value in (b"", "", 0, "x", b"x", -10**18, 10**18, None):
        frame({_FAR + 4096: value})
        frame({}, (7, 6, 0, 7))
    return checked


def expect(actual, expected):
    if actual != expected:
        raise AssertionError((actual, expected))


def precision(make):
    # Diagnostic counters only. No result depends on whether it was cached.
    calls = [0] * 4

    def query(q, read, ask):
        calls[q] += 1
        if q == 0:
            return read(63)
        if q == 1:
            return sum(read(i) for i in range(63, 1024, 128))
        if q == 2:
            return ask(0) + ask(1)
        return sum(read(i) for i in range(63, 16384, 64))  # all 256 blocks

    e = make((0,) * 16384, 4, query)
    expect(e.apply({}, (1, 0, 2, 3)), (0, 0, 0, 0))
    for bank in range(1, 16):
        expect(e.apply({63 + bank * 1024: 1}, (2, 0, 3, 1)), (0, 0, bank, 0))
    expect(calls, [1, 1, 1, 16])

    # The latest edits miss the dependencies, but the preceding ones hit.
    expect(e.apply({63: 7, 16383: 3}, ()), ())
    expect(e.apply({62: 8, 16382: 5}, ()), ())
    expect(e.apply({62: 8}, (0, 1, 2, 3)), (7, 7, 14, 25))
    for k in range(20):
        expect(e.apply({62: k, 16382: k}, ()), ())
    expect(e.apply({}, (3, 2, 1, 0)), (25, 14, 7, 7))
    expect(calls, [2, 2, 2, 17])


def folded(make):
    def query(q, read, ask):
        if q == 0:
            return read(16384)
        if q == 1:
            return ask(0) + sum(read(i) for i in range(2, 9))
        return ask(1) + read(65536)

    e = make((0,) * 65537, 3, query)
    roots = (2, 0, 1, 2)
    expect(e.apply({}, roots), (0, 0, 0, 0))
    expect(e.apply({16384: 4, 65536: 8}, ()), ())
    expect(e.apply({31: 1}, roots), (12, 4, 4, 12))
    expect(e.apply({1: 6, 65536: 9, 16384: 0}, roots), (9, 0, 0, 9))
    expect(e.apply({8: 7, 16384: 3, 1: 4}, roots), (19, 3, 10, 19))


def recovery(make):
    def chain(q, read, ask):
        total = sum(read(i) for i in range(1, 512, 64))
        if q:
            return total + ask(q - 1)
        mode = read(0)
        if mode == 1:
            raise LookupError
        if mode == 2:
            try:
                read(-1)
            except IndexError:
                return total
        if mode == 3:
            return False
        return total

    e = make((0,) * 512, 25, chain)
    for mode, error in enumerate((LookupError, RuntimeError, TypeError), 1):
        try:
            e.apply({0: mode, 1: mode}, (23,))
        except error:
            pass
        else:
            raise AssertionError("unexpected success with active accumulators")
        expect(e.apply({0: 0}, (23, 0)), (24 * mode, mode))
    try:
        e.apply({}, (24,))
    except ValueError:
        pass
    else:
        raise AssertionError("cached depth violation")
    e.clear()
    expect(e.apply({}, (23,)), (72,))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("module", type=Path, help="trusted local _fastqueries binary")
    path = parser.parse_args().module.resolve(strict=True)
    spec = spec_from_file_location("_fastqueries", path)
    if spec is None or not isinstance(spec.loader, ExtensionFileLoader):
        parser.error("expected a compiled extension for this interpreter")
    module = module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    frames = verify(module.make)
    precision(module.make)
    folded(module.make)
    recovery(module.make)
    print(f"Passed {frames} differential frames, precision, folding and recovery checks.")
