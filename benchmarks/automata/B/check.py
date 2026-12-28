"""Independent finite-state rescan, reuse and release checks."""

import gc
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
import weakref
from random import Random


class _Callback:
    __slots__ = ("_call", "__weakref__")
    __hash__ = None

    def __init__(self, call):
        self._call = call

    def __call__(self, *args):
        return self._call(*args)


def make_callbacks(transitions, costs):
    """Bind positional, unhashable callbacks to a paired lookup table."""
    table = tuple(tuple(zip(t, c)) for t, c in zip(transitions, costs))

    def step(data, state):
        assert type(data) is bytes and type(state) is int and 0 <= state < len(table)
        total = 0
        for byte in data:
            state, delta = table[state][byte]
            total += delta
        return state, total

    def scan(data):
        return tuple(step(data, state) for state in range(len(table)))

    def merge(left, right):
        assert len(left) == len(right) == len(table)
        return tuple((right[s][0], score + right[s][1]) for s, score in left)

    return _Callback(scan), _Callback(merge), _Callback(step)


def _rescan(data, transitions, costs, state=0):
    score = 0
    for byte in data:
        score += costs[state][byte]
        state = transitions[state][byte]
    return state, score


def verify(make):
    """Interleave independent scanners, including two with equal state counts."""
    rng = Random(2)
    docs = [b"", bytes(range(256)), rng.randbytes(6145), rng.randbytes(16387)]
    docs.append(docs[2])
    engines, tables, want, saved = [], [], [], []

    def record(i, reply):
        assert type(reply) is tuple and len(reply) == 2
        assert type(reply[0]) is type(reply[1]) is int
        assert reply == want[i]
        saved.append((reply, want[i]))

    for i, n in enumerate((1, 2, 5, 16, 5)):
        t = tuple(tuple(rng.randrange(n) for _ in range(256)) for _ in range(n))
        c = tuple(tuple(rng.randrange(-10**7, 10**7) for _ in range(256)) for _ in range(n))
        tables.append((t, c))
        scan, merge, step = make_callbacks(t, c)
        probe = bytes(range(256))
        assert merge(scan(probe[:97]), scan(probe[97:])) == tuple(
            _rescan(probe, t, c, s) for s in range(n))
        want.append(_rescan(docs[i], t, c))
        engines.append(make(docs[i], scan, merge, step, n))
        record(i, engines[i].value())

    order = list(range(len(docs)))
    edits = 0
    for turn in range(64):
        rng.shuffle(order)
        for i in order:
            doc = docs[i]
            n = len(doc)
            phase = (turn + 5 * i) % 32
            a = rng.randrange(n + 1)
            b = min(n, a + rng.choice((0, 1, rng.randrange(1025))))
            data = rng.randbytes(rng.choice((0, 1, rng.randrange(1025))))
            if phase == 0:
                a, b, data = 0, n, b""
            elif phase == 1:
                a, b, data = 0, n, rng.randbytes(rng.randrange(4096, 12289))
            elif phase == 2:
                a, b, data = 0, 1, b"\x00\xff"
            elif phase == 3:
                a, b, data = n, n, bytes(range(256))
            elif phase == 4:
                data = doc[a:b]
            elif phase == 5:
                a, b, data = 0, n, rng.randbytes(8193)
            elif phase == 6:
                a, b, data = n // 4, 3 * n // 4, b""
            docs[i] = doc[:a] + data + doc[b:]
            want[i] = _rescan(docs[i], *tables[i])
            record(i, engines[i].replace(a, b, data))
            edits += 1
            for j in order:
                record(j, engines[j].value())
    engines.clear()
    assert all(reply == expected for reply, expected in saved)
    return edits


def _cycling_tables():
    # Selectors below 64 set a phase. A reset at 255 makes paths meet.
    t = tuple(tuple(b % 16 if b < 64 else 5 if b == 255 else 15 if b == 254 else s
                    for b in range(256)) for s in range(16))
    c = tuple(tuple(b - 32 + s if b < 64 else -(2**31) + s if b == 255
                    else (2 * s - 15) * 1_000_003 for b in range(256))
              for s in range(16))
    return t, c


def cycling(make, reset):
    t, c = _cycling_tables()
    scan, merge, step = make_callbacks(t, c)
    width = 1024
    doc = b"\0" + b"A" * (width - 1) + b"".join(bytes([k]) * width for k in range(66, 74))
    if reset:
        doc = doc[:3 * width] + b"\xff" + doc[3 * width + 1:]
    calls, visits = [], []

    def counted(data, state):
        calls.append(len(data))
        if len(data) == width and data[0] >= 66:
            visits.append((data[0], state))
        return step(data, state)

    e = make(doc, scan, merge, counted, 16)
    assert e.value() == _rescan(doc, t, c)

    def edit(a, b, data):
        nonlocal doc
        doc = doc[:a] + data + doc[b:]
        actual = e.replace(a, b, data)
        before = len(calls)
        assert actual == _rescan(doc, t, c) == e.value() == e.value()
        assert len(calls) == before
        return actual

    for selector in range(1, 64):
        old = len(calls)
        edit(0, 1, bytes([selector]))
        if selector >= 18:
            assert calls[old:] == [1]  # The inner and outer suffixes are warm.
    want = 3 * 16 + 5 if reset else 8 * 16
    assert len(visits) == len(set(visits)) == want
    report = len(calls), sum(calls), len(visits)

    if not reset:
        # Changing this byte preserves the entire current path at phase 15.
        # It changes what must happen when we later enter the block at zero.
        p = 3 * width + 127
        old_byte, old_answer = doc[p:p + 1], e.value()
        forced = edit(p, p + 1, b"\xfe")
        assert forced == old_answer
        after = edit(0, 1, b"\0")
        assert after == (15, -32 + 15 * (len(doc) - 2 * p - 1) * 1_000_003)
        for i in range(1, 16):
            edit(0, 1, bytes([i]))
        restored = edit(p, p + 1, old_byte)
        assert restored == (15, -17 + 15 * (len(doc) - 1) * 1_000_003)
        edit(0, 1, b"\0")
        piece = doc[width:2 * width]
        edit(width, 2 * width, b"")
        edit(0, 1, b"\x07")
        edit(width, width, piece)
        edit(0, 1, b"\x0e")
    return report


def equal_pieces(make):
    t, c = _cycling_tables()
    scan, merge, step = make_callbacks(t, c)
    run = b"A" * 1024
    doc = b"\0" + run[1:] + run * 8
    observed = []

    def counted(data, state):
        if data == run:
            observed.append(state)
        return step(data, state)

    e = make(doc, scan, merge, counted, 16)
    assert e.value() == _rescan(doc, t, c)
    for i in range(1, 32):
        data = bytes([i])
        doc = data + doc[1:]
        answer = e.replace(0, 1, data)
        assert answer == _rescan(doc, t, c)
    assert observed == list(range(16))

    # Local transitions can be shared. Suffixes and mutations cannot.
    for offset, value in ((3100, 254), (3100, 4), (0, 1), (6000, 255), (0, 3), (3100, 65)):
        data = bytes([value])
        doc = doc[:offset] + data + doc[offset + 1:]
        answer = e.replace(offset, offset + 1, data)
        assert answer == _rescan(doc, t, c)


def boundaries(make):
    # Both signs exceed the range of a 32-bit running total.
    t = ((0,) * 256,)
    c = (tuple(2**31 - 1 if b else -(2**31) for b in range(256)),)
    doc = b"\xff"
    e = make(doc, *make_callbacks(t, c), 1)

    def edit(a, b, data):
        nonlocal doc
        assert 0 <= a <= b <= len(doc)
        doc = doc[:a] + data + doc[b:]
        answer = e.replace(a, b, data)
        assert answer == _rescan(doc, t, c) == e.value()
        return answer

    edit(1, 1, bytes(4097))
    edit(1, len(doc), b"")
    edit(0, 0, b"x" * 4097)
    edit(0, len(doc), bytes(65537))
    edit(0, len(doc), b"x" * 65537)
    for i in range(1, 65):
        edit(1023 + i, 1023 + i, bytes([i]))
    edit(1024, 1088, b"")
    edit(3000, 3000, b"\0")
    edit(3001, 3001, b"01")
    edit(3003, 3003, b"\xff")
    edit(3001, 3004, b"\x07")
    edit(3001, 3002, b"")
    edit(0, len(doc), doc[:4096] + b"changed" + doc[4096:])
    edit(0, len(doc), doc[1:])
    edit(1, len(doc) - 1, b"")
    edit(0, 2, b"")
    edit(0, 0, b"")


def release(make):
    t, c = _cycling_tables()
    enabled = gc.isenabled()
    gc.disable()
    try:
        handles = make_callbacks(t, c)
        refs = [weakref.ref(f) for f in handles]
        e = make(b"A" * 8192, *handles, 16)
        refs.append(weakref.ref(e))
        other = make(b"B", *make_callbacks(t, c), 16)
        saved = []
        for i in range(16):
            saved.append(e.replace(0, 1, bytes([i])))
        del handles, e
        if sys.implementation.name == "cpython":
            assert all(ref() is None for ref in refs)
        else:
            gc.collect()
            assert all(ref() is None for ref in refs)
        assert other.value() == _rescan(b"B", t, c)
        for i, reply in enumerate(saved):
            assert reply == _rescan(bytes([i]) + b"A" * 8191, t, c)
    finally:
        if enabled:
            gc.enable()


def main():
    spec = spec_from_file_location("_editable_automaton", Path(__file__).with_name("engine.py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    make = module.make
    edits = verify(make)
    equal_pieces(make)
    boundaries(make)
    release(make)
    print(f"Passed {edits} interleaved edits, shared pieces, boundaries and release checks.")
    for reset in (False, True):
        calls, volume, visits = cycling(make, reset)
        mode = "Reset in third block" if reset else "Persistent phases"
        print(f"{mode} used {calls} step calls on {volume:,} bytes, "
              f"including {visits} unchanged outer block transitions.")


if __name__ == "__main__":
    main()
