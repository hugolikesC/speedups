"""Give the directory containing the reviewed experiment as the argument."""

from dataclasses import dataclass
from itertools import product
from random import Random
import sys


@dataclass
class Counts:
    calls: int = 0
    writes: int = 0
    cuts: int = 0
    marks: int = 0
    removals: int = 0
    probes: int = 0
    compares: int = 0
    carries: int = 0
    audits: int = 0
    credit: int = 0
    declined: int = 0

    def charged(self):
        return (self.marks + self.removals + self.probes + self.compares
                + self.carries + self.audits)


def blocks(initial, events, start, step, width=8):
    """Cache one input/output pair per complete block. Recompute partial tails."""
    data = list(initial)
    cache = [None] * (len(data) // width)
    out, c = [], Counts()
    for event in events:
        if type(event) is not int:
            i, data_value = event
            data[i] = data_value
            if i // width < len(cache):
                cache[i // width] = None
                c.marks += 1
            continue
        state = start
        whole = event // width
        for j in range(whole):
            c.probes += 1
            entry = cache[j]
            if entry is not None:
                c.compares += 1
                if entry[0] == state:
                    state = entry[1]
                    continue
            before = state
            for i in range(j * width, (j + 1) * width):
                state = step(state, data[i])
                c.calls += 1
            cache[j] = before, state
            c.writes += 1
        for i in range(whole * width, event):
            state = step(state, data[i])
            c.calls += 1
        out.append(state)
    return out, c


def frontier(initial, events, start, step, guard=True):
    """Keep the first suspect edge in a scalar and process a whole gap at once."""
    data = list(initial)
    states = [start] * (len(data) + 1)
    out, c = [], Counts()
    valid = high = bits = 0
    for event in events:
        if type(event) is not int:
            i, value = event
            data[i] = value
            if i >= high:
                continue
            if c.declined:
                high = valid = i
                c.cuts += 1
                continue
            bits |= 1 << i
            valid = min(valid, i)
            c.marks += 1
        else:
            k = event
            if k <= valid:
                out.append(states[k])
                continue
            repairing = valid < high
            while valid < high and valid < k:
                # Remove this edit. Stop at the next independent edit or k.
                bits &= bits - 1
                c.removals += 1
                stop = high
                if bits:
                    stop = (bits & -bits).bit_length() - 1
                    c.probes += 1
                end = min(k, stop)
                while valid < end:
                    new = step(states[valid], data[valid])
                    valid += 1
                    c.calls += 1
                    c.compares += 1
                    if new == states[valid]:
                        c.credit += end - valid
                        valid = stop
                        break
                    states[valid] = new
                    c.writes += 1
                if valid < stop:
                    # Interrupted by a read before reconvergence.
                    bits |= 1 << valid
                    c.carries += 1
            while high < k:
                states[high + 1] = step(states[high], data[high])
                high += 1
                valid = high
                c.calls += 1
                c.writes += 1
            out.append(states[k])
            if not repairing:
                continue
        if guard:
            c.audits += 1
            if c.charged() > 32 + 4 * c.credit:
                high, bits, c.declined = valid, 0, 1
    return out, c


def stock(qty, change):
    return max(0, min(100, qty + change))


def trace(short_reads, refill):
    initial = ((0, 100, -20, -20, -20, -20, -20, -1) if refill else (1, 0) * 4) * 8
    events = [64]
    for r in range(24):
        events.append((8, r + 2))
        if r == 0:
            events.extend([8] * short_reads)
        events.extend((64, 9))
    return initial, events


def oracle(initial, events, start, step):
    data = list(initial)
    out = []
    for e in events:
        if type(e) is int:
            s = start
            for i in range(e):
                s = step(s, data[i])
            out.append(s)
        else:
            data[e[0]] = e[1]
    return tuple(out)


def verify(shared, data, events, start, step, name=None):
    expect = oracle(data, events, start, step)
    saved = []
    direct = sum(e for e in events if type(e) is int)
    if name:
        print(name, "reads", len(expect), "edits", len(events) - len(expect), "direct", direct)
    for policy in ("prefix", "repair", "guard"):
        result, w = shared(data, iter(events), start, step, policy)
        assert tuple(result) == expect
        saved.append(result)
        if policy == "prefix":
            prefix = w.calls
        assert w.calls + w.credit <= prefix <= direct
        if policy == "guard":
            assert w.upkeep() <= 32 + 4 * w.credit + 3 * len(data) + 3
        if name:
            print(policy, w.calls, w.stores, w.cuts, w.marks, w.probes,
                  w.checks, w.pushes, w.audits, w.credit, w.declined, w.upkeep())
    for label, method in (("blocks", blocks), ("front", frontier)):
        result, c = method(data, iter(events), start, step)
        assert tuple(result) == expect
        saved.append(result)
        if method is frontier:
            assert c.calls + c.credit <= prefix
            assert c.charged() <= 32 + 4 * c.credit + 3 * len(data) + 3
        if name:
            print(label, *vars(c).values(), c.charged())
    result, c = frontier(data, iter(events), start, step, guard=False)
    assert tuple(result) == expect and c.calls + c.credit <= prefix
    assert all(tuple(old) == expect for old in saved)


def main(shared):
    print("AV: calls stores cuts marks probes checks pushes audits credit declined U")
    print("ours: calls writes cuts marks removals probes compares carries audits credit declined charged")
    for r, refill in ((0, True), (15, True), (16, True), (0, False)):
        verify(shared, *trace(r, refill), 0, stock, f"short={r} refill={refill}")
    # A long initial propagation, then a permanent refill caps all later edits.
    phase = [64, (0, 1), 64, (9, 100), 64]
    for r in range(24):
        phase.extend(((8, r + 2), 64, 9))
    verify(shared, (0,) * 64, phase, 0, stock, "phase")
    verify(shared, (), (0, 0), 0, stock)
    actions = (0, 1, 2, (0, 1), (0, -7), (1, 100), (1, 0))
    for events in product(actions, repeat=4):
        verify(shared, (2, -1), events, 5, stock)
    for seed in (1, 2):
        draw = Random(seed).random
        for n in (1, 7, 8, 9, 31, 64):
            for _ in range(8):
                data = tuple(int(241 * draw()) - 120 for _ in range(n))
                events = tuple(int((n + 1) * draw()) if draw() < 0.5 else
                               (int(n * draw()), int(241 * draw()) - 120)
                               for _ in range(96))
                verify(shared, data, events, 37, stock)
    print("All ordered replies, retained values and bounds passed.")


if __name__ == "__main__":
    sys.path.insert(0, sys.argv[1])
    from experiment import shared
    main(shared)
