"""Ordered point reads on a frozen event log. See idea.md for the contract."""

from dataclasses import dataclass
from itertools import islice


@dataclass
class Work:
    batches: int = 0
    replies: int = 0
    back: int = 0
    front: int = 0
    steps: int = 0
    checks: int = 0
    row_maps: int = 0
    plan_maps: int = 0
    sort_cmps: int = 0
    spans: int = 0
    peak_spans: int = 0
    peak_keys: int = 0
    probes: int = 0


def answers(method, rows, requests, initial, step, work, width=32):
    """Consume at most one bounded request batch before yielding its replies."""
    if width < 1:
        raise ValueError("width must be positive")
    source = iter(requests)
    while batch := tuple(islice(source, width)):
        work.batches += 1
        work.replies += len(batch)
        yield from method(rows, batch, initial, step, work)


def _seed(rows, cut, wanted, initial, w):
    for i in range(cut - 1, -1, -1):
        w.back += 1
        key, reset, arg = rows[i]
        if reset:
            w.checks += 1
            if key == wanted:
                return i + 1, arg
    return 0, initial


def direct(rows, batch, initial, step, w):
    """Independently locate the latest assignment and replay from it per read."""
    out = []
    for cut, wanted in batch:
        start, state = _seed(rows, cut, wanted, initial, w)
        w.front += cut - start
        for i in range(start, cut):
            key, reset, arg = rows[i]
            if not reset:
                w.checks += 1
                if key == wanted:
                    state = step(state, arg)
                    w.steps += 1
        out.append(state)
    return out


class _Cut:
    """Instrument stable sorting without relying on key identity."""
    __slots__ = ("cut", "work")

    def __init__(self, cut, work):
        self.cut, self.work = cut, work

    def __lt__(self, other):
        self.work.sort_cmps += 1
        return self.cut < other.cut


def grouped(rows, batch, initial, step, w):
    """One scan per requested slot, starting at its first needed assignment."""
    groups = {}
    for i, (_, key) in enumerate(batch):
        groups.setdefault(key, []).append(i)
    w.plan_maps += len(batch)
    w.peak_keys = max(w.peak_keys, len(groups))
    out = [None] * len(batch)
    for key, indices in groups.items():
        indices.sort(key=lambda i: _Cut(batch[i][0], w))
        pos, state = _seed(rows, batch[indices[0]][0], key, initial, w)
        for i in indices:
            cut = batch[i][0]
            w.front += cut - pos
            w.checks += cut - pos
            for j in range(pos, cut):
                slot, reset, arg = rows[j]
                if slot == key:
                    if reset:
                        state = arg
                    else:
                        state = step(state, arg)
                        w.steps += 1
            pos = cut
            out[i] = state
    return out


def _windows(rows, batch, order, initial, w):
    # Reverse demand discovery. The first request seen per slot is the last
    # one to emit for that span, including ties at identical cut positions.
    waiting = {}
    spans = []
    left = len(order)
    budget = batch[order[-1]][0] // 8
    while budget and (left or waiting):
        if not waiting:
            pos = batch[order[left - 1]][0]
        while left and batch[order[left - 1]][0] == pos:
            left -= 1
            i = order[left]
            waiting.setdefault(batch[i][1], i)
        w.peak_keys = max(w.peak_keys, len(waiting))
        if not pos:
            break
        pos -= 1
        key, reset, arg = rows[pos]
        budget -= 1
        w.back += 1
        if reset:
            w.row_maps += 1
            last = waiting.pop(key, None)
            if last is not None:
                spans.append((pos + 1, key, last, arg))

    # Keep completed spans. Unresolved demands start at zero and replay
    # ordinary assignments, even if the budget ran out mid-lifetime.
    while left:
        left -= 1
        i = order[left]
        waiting.setdefault(batch[i][1], i)
    for key, last in waiting.items():
        spans.append((0, key, last, initial))
    w.peak_keys = max(w.peak_keys, len(waiting))
    w.plan_maps += len(order)
    w.spans += len(spans)
    w.peak_spans = max(w.peak_spans, len(spans))
    return spans


def _advance(rows, start, end, active, step, w):
    w.front += end - start
    w.row_maps += end - start
    for i in range(start, end):
        key, reset, arg = rows[i]
        cell = active.get(key)
        if cell is not None:
            if reset:
                cell[0] = arg
            else:
                cell[0] = step(cell[0], arg)
                w.steps += 1


def _batch(rows, batch, initial, step, w, backwards):
    order = sorted(range(len(batch)), key=lambda i: _Cut(batch[i][0], w))
    active = {}
    if backwards and batch[order[-1]][0] >= 8:
        spans = _windows(rows, batch, order, initial, w)
    else:
        # Simple sparse forward sweep. Retire each key just after its last read.
        spans = []
        for i in order:
            active[batch[i][1]] = [initial, i]
        w.plan_maps += len(order)
        w.peak_keys = max(w.peak_keys, len(active))
    pos = 0
    out = [None] * len(batch)
    for i in order:
        cut, key = batch[i]
        while spans and spans[-1][0] <= cut:
            start, slot, last, seed = spans.pop()
            if active:
                _advance(rows, pos, start, active, step, w)
            pos = start
            active[slot] = [seed, last]
            w.plan_maps += 1
            w.peak_keys = max(w.peak_keys, len(active))
        _advance(rows, pos, cut, active, step, w)
        pos = cut
        out[i], last = active[key]
        w.plan_maps += 1
        if i == last:
            del active[key]
            w.plan_maps += 1
    return out


def sweep(rows, batch, initial, step, w):
    return _batch(rows, batch, initial, step, w, False)


def bounded(rows, batch, initial, step, w):
    if len(batch) == 1:
        return direct(rows, batch, initial, step, w)
    # Decline sorting if every read directly follows an assignment to its slot.
    out = []
    for cut, wanted in batch:
        if not cut:
            out.append(initial)
            continue
        key, reset, arg = rows[cut - 1]
        w.probes += 1
        w.checks += int(reset)
        if not reset or key != wanted:
            return _batch(rows, batch, initial, step, w, True)
        out.append(arg)
    return out


def examples():
    # 7,168 one-off slots and four slots repeatedly reassigned across 16 epochs.
    rows = [(100 + i, True, i % 127) for i in range(8192)]
    for base in range(0, len(rows), 512):
        for key in range(4):
            rows[base + key] = (key, True, base // 64 + key)
            for j in range(1, 16):
                rows[base + 32 * j + key] = (key, False, j - 5)

    def requests(epochs, times):
        q = [(512 * e + 32 * t + 4, k) for e in epochs for t in times for k in range(4)]
        return [q[13 * i % len(q)] for i in range(len(q))]

    tail = requests([15], range(1, 9))
    yield "tail", rows, tail
    yield "separated", rows, requests([3, 7, 11, 15], [1, 2])
    yield "absent", rows, [(7940, -1)] + tail[1:]
    once = [(i + 1, 100 + i) for i in range(9, 8192, 256)]
    yield "one-off", rows, once
    yield "near-miss", rows, [(c + 1, k) for c, k in once]
    yield "no-resets", [(k, False, a) for k, _, a in rows], tail


def demo():
    def adjust(value, delta):
        return min(255, max(0, value + delta))

    print("case method replies probes back front steps checks row_maps plan_maps sort_cmps spans peak_keys")
    for name, rows, q in examples():
        oracle = None
        for method in (direct, grouped, sweep, bounded):
            w = Work()
            result = list(answers(method, rows, q, 0, adjust, w))
            if oracle is None:
                oracle = result
            assert result == oracle and len(result) == len(q)
            print(name, method.__name__, w.replies, w.probes, w.back, w.front, w.steps,
                  w.checks, w.row_maps, w.plan_maps, w.sort_cmps,
                  w.spans, w.peak_keys)


if __name__ == "__main__":
    demo()
