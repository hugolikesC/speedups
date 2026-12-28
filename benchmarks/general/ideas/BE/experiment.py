"""Bounded replay of ordered command spans, with exact dynamic input guards."""

from collections import Counter, OrderedDict
from random import Random


class _Port:
    def __init__(self, initial):
        self.data = list(initial)
        self.reads = self.writes = 0

    def read(self, i):
        self.reads += 1
        return self.data[i]

    def write(self, i, value):
        self.writes += 1
        self.data[i] = value


class _Trace:
    def __init__(self, port, budget):
        self.port = port
        self.left = budget
        self.need = {}
        self.put = {}

    def read(self, i):
        value = self.port.read(i)
        if self.left >= 0 and i not in self.put and i not in self.need:
            self.left -= 1
            if self.left >= 0:
                self.need[i] = value
        return value

    def write(self, i, value):
        self.port.write(i, value)
        if self.left >= 0:
            if i not in self.put:
                self.left -= 1
            if self.left >= 0:
                self.put[i] = value


def _finish(port, out, counts):
    counts['items'] += len(out)
    counts['reads'] += port.reads
    counts['writes'] += port.writes
    counts['state'] += len(port.data)
    return tuple(out), tuple(port.data)


def direct(step, initial, commands, counts):
    port = _Port(initial)
    out = [step(port, t) for t in commands]
    counts['steps'] += len(out)
    return _finish(port, out, counts)


class Replay:
    """One fixed step function and slot schema. Counts belong to the caller."""

    def __init__(self, step, block=32, capacity=64, budget=32,
                 *, seek=True, whole=False):
        assert block > 0 and capacity > 0 and budget >= 0
        self.step = step
        self.block = block
        self.table = OrderedDict()
        self.capacity = capacity
        self.budget = budget
        self.seek = seek
        self.whole = whole

    def _slot(self, seq, i):
        b = self.block
        return seq[i], seq[i + b // 2], seq[i + b - 1]

    def _find(self, seq, i, counts):
        b = self.block
        stop = min(i + (b if self.seek else 1), len(seq) - b + 1)
        failed = 0
        for j in range(i, stop):
            slot = self._slot(seq, j)
            if j == i:
                first_slot = slot
            counts['probes'] += 1
            old = self.table.get(slot)
            if old is not None:
                counts['tests'] += 1
                if old[0] == seq[j:j + b]:
                    return j, slot, old
                failed += 1
                if failed == 4:  # repetitive anchors: cap the cost of full slices
                    break
        return i, first_slot, None

    def _record(self, port, span, slot, counts):
        if self.whole:  # ablation: require and restore the entire state
            need = tuple(enumerate(port.data))
            reply = tuple(self.step(port, t) for t in span)
            put = tuple(enumerate(port.data))
        else:
            trace = _Trace(port, self.budget)
            before = port.reads + port.writes
            reply = tuple(self.step(trace, t) for t in span)
            counts['traced'] += port.reads + port.writes - before
            if trace.left < 0:
                counts['overflow'] += 1
                return reply
            need, put = tuple(trace.need.items()), tuple(trace.put.items())
        counts['guards'] += len(need)
        counts['patches'] += len(put)
        if slot in self.table:
            counts['replace'] += 1
        elif len(self.table) == self.capacity:
            self.table.popitem(last=False)
            counts['evict'] += 1
        self.table[slot] = (span, need, put, reply)
        counts['store'] += 1
        return reply

    def run(self, initial, commands, counts):
        port = _Port(initial)
        out = []
        i = streak = replayed = 0
        b = self.block
        cold = not self.table
        while i + b <= len(commands):
            if cold:
                if i // b >= self.capacity:
                    break
                slot, old = self._slot(commands, i), None
                counts['seeded'] += 1
            else:
                j, slot, old = self._find(commands, i, counts)
                # Gap commands can change the very slots the guard needs.
                while i < j:
                    out.append(self.step(port, commands[i]))
                    i += 1
                    counts['gap'] += 1
            if old is not None:
                span, need, put, reply = old
                for key, expected in need:
                    counts['checked'] += 1
                    if port.data[key] != expected:
                        counts['stale'] += 1
                        break
                else:
                    for key, value in put:
                        port.data[key] = value
                    counts['restored'] += len(put)
                    counts['hits'] += 1
                    out.extend(reply)
                    replayed += b
                    streak = 0
                    i += b
                    continue
            else:
                span = commands[i:i + b]
                counts['slices'] += 1
            out.extend(self._record(port, span, slot, counts))
            i += b
            streak += 1
            if streak == 4 and (not cold or not self.table):
                break
        counts['tail'] += len(commands) - i
        for j in range(i, len(commands)):
            out.append(self.step(port, commands[j]))
        counts['steps'] += len(commands) - replayed
        return _finish(port, out, counts)


def reserve(p, token):
    """Fill from the primary bin if possible, else try the backup."""
    item, units = divmod(token, 16)
    for bin_id in (2 * item, 2 * item + 1):
        stock = p.read(bin_id)
        if units <= stock:
            p.write(bin_id, stock - units)
            return bin_id
    return -1


_GUIDES = ((-128, 5), (-99, 40), (-87, -69), (-46, 128),
           (-21, 70), (-2, -46), (0, 0), (18, 27),
           (30, 43), (54, -27), (68, 32), (100, 20),
           (117, -93), (162, 65), (217, 0), (244, 100))


def plot(p, token):
    """Move a layer's pen. Emit the endpoint and its nearest snap guide."""
    layer, code = divmod(token, 1024)
    d, op = divmod(code, 4)
    x, y = layer * 2, layer * 2 + 1
    if op == 0:
        p.write(x, p.read(x) + d - 128)
    elif op == 1:
        p.write(y, p.read(y) + d - 128)
    elif op == 2:
        a, b = p.read(x), p.read(y)
        p.write(x, -b)
        p.write(y, a)
    else:
        p.write(x, d)
        p.write(y, 0)
    a, b = p.read(x), p.read(y)
    best = None
    for j, (u, v) in enumerate(_GUIDES):
        distance = (a - u) ** 2 + (b - v) ** 2
        if best is None or distance < best:
            best, guide = distance, j
    return a, b, guide


def columns(p, char):
    """Map text units to display columns after tab expansion and line breaks."""
    if char == 10:
        col = 0
    else:
        col = p.read(0)
        col += 8 - col % 8 if char == 9 else 1
    p.write(0, col)
    return col


def running(p, delta):
    total = p.read(0) + delta
    p.write(0, total)
    return total


def revisions(base):
    yield base
    for k in range(1, 8):
        j = 47 + 109 * k
        if k % 3 == 1:
            base = base[:j] + base[j - 1:j] + base[j:]
        elif k % 3 == 2:
            base = base[:j] + base[j + 2:]
        else:
            base = base[:j] + base[j:j + 5][::-1] + base[j + 5:]
        yield base


def examples():
    rng = Random(1)
    orders = tuple(16 * (i // 11) + 1 + int(8 * rng.random()) for i in range(1024))
    pens = tuple(1024 * (i // 61) + int(1024 * rng.random()) for i in range(1024))
    alphabet = (9, 10, 32, *range(97, 123))
    text = tuple(alphabet[int(len(alphabet) * rng.random())] for _ in range(1024))
    yield 'orders', reserve, (14, 27) * 94, revisions(orders)
    yield 'plot', plot, (0, 0) * 17, revisions(pens)
    yield 'columns', columns, (0,), revisions(text)
    # The suffix remains identical but its live input never agrees again.
    yield 'carry', running, (0,), ((k,) + orders[1:] for k in range(8))
    yield 'fresh', columns, (0,), (tuple(range(1024 * k, 1024 * (k + 1))) for k in range(8))
    # Many identical three-token anchors, but a different interior in every block.
    yield 'aliases', running, (0,), (
        tuple(32 * k + i // 32 + 1 if i % 32 == 30 else 0 for i in range(1024))
        for k in range(8))


def demo():
    names = ('items steps reads writes state seeded probes tests slices '
             'checked restored traced guards patches store replace evict overflow '
             'hits stale gap tail').split()
    print('case mode', *names)
    for name, step, initial, streams in examples():
        modes = [('direct', None), ('aligned', Replay(step, seek=False)),
                 ('whole', Replay(step, whole=True)), ('seek', Replay(step))]
        totals = [Counter() for _ in modes]
        for index, seq in enumerate(streams):
            expected = direct(step, initial, seq, totals[0])
            for (_, engine), counts in zip(modes[1:], totals[1:]):
                if engine.run(initial, seq, counts) != expected:
                    raise AssertionError((name, index))
            if index == 0:
                print(name, 'cold', *(totals[-1][k] for k in names))
        for (mode, _), counts in zip(modes, totals):
            print(name, mode, *(counts[k] for k in names))


if __name__ == '__main__':
    demo()
