"""Editable byte scans. Run with python3 -B experiment.py."""

from dataclasses import dataclass


@dataclass
class Counts:
    zero: int = 0
    put: int = 0
    raw_move: int = 0
    state_move: int = 0
    calls: int = 0
    export: int = 0
    seeds: int = 0
    peeks: int = 0
    probes: int = 0
    moves: int = 0
    scans: int = 0

    def writes(self):
        return (self.zero + self.put + self.raw_move + self.state_move
                + self.calls + self.export)

    def reads(self):
        return self.writes() - self.zero + self.seeds + self.peeks


class Dense:
    """Packed baseline. Retain the valid prefix and rescan the rest."""

    def __init__(self, step, initial, data, capacity):
        assert len(data) <= capacity
        self.step = step
        self.initial = initial
        self.raw = memoryview(bytearray(capacity))
        self.trace = memoryview(bytearray(capacity))
        self.n = self.cut = len(data)
        self.c = Counts(zero=2 * capacity, put=self.n)
        self.raw[:self.n] = data
        self._scan(0, self.n, initial)

    def _scan(self, lo, hi, state):
        if lo < hi:
            self.c.calls += hi - lo
            self.c.scans += 1
            step, raw, trace = self.step, self.raw, self.trace
            for i in range(lo, hi):
                state = step(state, raw[i])
                trace[i] = state
        return state

    def _before(self, i):
        if not i:
            return self.initial
        self.c.seeds += 1
        return self.trace[i - 1 if i <= self.cut else i - 1 + len(self.raw) - self.n]

    def _move(self, lo, hi, delta, both):
        if lo < hi and delta:
            # Equal-sized contiguous byte views, including overlapping ranges.
            self.raw[lo + delta:hi + delta] = self.raw[lo:hi]
            self.c.raw_move += hi - lo
            self.c.moves += 1
            if both:
                self.trace[lo + delta:hi + delta] = self.trace[lo:hi]
                self.c.state_move += hi - lo
                self.c.moves += 1

    def snapshot(self):
        self.c.export += self.n
        right = self.cut + len(self.raw) - self.n
        return b''.join((self.trace[:self.cut], self.trace[right:]))

    def edit(self, a, b, data):
        delta = len(data) - (b - a)
        self._move(b, self.n, delta, False)
        self.raw[a:a + len(data)] = data
        self.c.put += len(data)
        self.n += delta
        self.cut = self.n
        self._scan(a, self.n, self._before(a))
        return self.snapshot()


class Repair(Dense):
    """Use the packed answer as checkpoints, with a gap at the last size change."""

    fixed_end = False
    reuse = True

    def _spans(self, a, b):
        if a < self.cut:
            yield a, min(b, self.cut)
        if self.cut < b:
            free = len(self.raw) - self.n
            yield max(a, self.cut) + free, b + free

    def _splice(self, a, b, size):
        delta = size - (b - a)
        if not delta:
            return  # Patch in place even if the edit straddles the gap.
        free = len(self.raw) - self.n
        if self.fixed_end:
            self._move(b, self.n, delta, True)
            self.cut = self.n + delta
        else:
            # Slide surviving bytes only. An edit covering the gap moves none.
            if b < self.cut:
                self._move(b, self.cut, free, self.reuse)
            elif a > self.cut:
                self._move(self.cut + free, a + free, -free, True)
            self.cut = a + size
        self.n += delta

    def edit(self, a, b, data):
        state = self._before(a)
        suffix = self.reuse and b < self.n
        if suffix:
            old = state if a == b else self._before(b)
        self._splice(a, b, len(data))
        stop = a + len(data)
        src = memoryview(data)
        used = 0
        for lo, hi in self._spans(a, stop):
            self.raw[lo:hi] = src[used:used + hi - lo]
            used += hi - lo
            state = self._scan(lo, hi, state)
        self.c.put += used

        if not self.reuse:
            for lo, hi in self._spans(stop, self.n):
                state = self._scan(lo, hi, state)
        elif suffix:
            self.c.probes += 1
            if state != old:
                self._repair(stop, state)
        return self.snapshot()

    def _repair(self, start, state):
        # Check after groups of 1, 4, 16, 64, ... bytes. A missed
        # earlier match only repeats work. The probe count grows logarithmically.
        width = 1
        for lo, hi in self._spans(start, self.n):
            while lo < hi:
                end = min(lo + width, hi)
                old = self.trace[end - 1]
                self.c.peeks += 1
                state = self._scan(lo, end, state)
                self.c.probes += 1
                if state == old:
                    return
                lo = end
                width *= 4


class FlatRepair(Repair):
    """Control with the same checkpoint rule and a fixed gap at the end."""

    fixed_end = True


class GapRescan(Repair):
    """Control using a movable gap but no suffix checkpoints."""

    reuse = False


def lexer(s, x):
    # Outside, in quotes, escaped in quotes, line comment.
    if x == 10:
        return 0
    if s == 3:
        return 3
    if s == 2:
        return 1
    if s == 1:
        return 2 if x == 92 else 0 if x == 34 else 1
    return 3 if x == 35 else int(x == 34)


def level(s, x):
    # Stock movements -128..127 with a 255-unit storage limit.
    return max(0, min(255, s + x - 128))


def smooth(s, x):
    # Integer one-pole filter on a sampled signal.
    return (s + x) // 2


def reference(step, initial, data):
    result = bytearray()
    state = initial
    for token in data:
        state = step(state, token)
        result.append(state)
    return bytes(result)


def run(step, initial, data, capacity, edits):
    methods = [cls(step, initial, data, capacity)
               for cls in (Dense, FlatRepair, GapRescan, Repair)]
    expected = reference(step, initial, data)
    setup = []
    for method in methods:
        answer = method.snapshot()
        assert answer == expected
        setup.append(method.c)
        method.c = Counts()
    assert all(c == setup[0] for c in setup)
    saved = []
    for a, b, payload in edits:
        assert 0 <= a <= b <= len(data)
        data = data[:a] + payload + data[b:]
        assert len(data) <= capacity
        expected = reference(step, initial, data)
        for method in methods:
            answer = method.edit(a, b, payload)
            assert type(answer) is bytes and answer == expected
            # Also catch latent input corruption masked by a constant transition.
            cut = method.cut
            right = cut + capacity - method.n
            assert data == b''.join((method.raw[:cut], method.raw[right:]))
            if len(saved) < len(methods):
                saved.append((answer, expected))
    for answer, expected in saved:
        assert answer == expected
    return setup[0], [m.c for m in methods]


def local_edits(n, palette):
    sizes = ((0, 2), (1, 0), (2, 1), (3, 3), (0, 1), (3, 0), (1, 3), (2, 2))
    for i in range(64):
        pos = n // 4 + (13 * i) % 59 - 29
        remove, add = sizes[i % len(sizes)]
        start = (7 * i) % len(palette)
        yield pos, pos + remove, (palette * 2)[start:start + add]


def cases():
    n = 4096
    for name, step, initial, tile in (
        ('text', lexer, 0, b'key="a\\"#x" # note\n'),
        ('stock', level, 100, bytes((241, 239, 188, 134, 127, 12, 8, 51))),
        ('signal', smooth, 128, bytes(range(0, 256, 3)) + bytes(range(255, -1, -3))),
    ):
        data = (tile * (n // len(tile) + 1))[:n]
        yield name, step, initial, data, list(local_edits(n, tile))
    neutral = bytes([128]) * n
    distant = [(0, 0, b'\x81'), (n + 1, n + 1, b'\x81'),
               (0, 1, b''), (n, n + 1, b'')] * 16
    yield 'distant', level, 100, neutral, distant
    yield 'no-sync', level, 100, neutral, [(0, 1, b'\x81'), (0, 1, b'\x80')] * 32


def boundaries():
    for step, initial, x, y in ((lexer, 0, 34, 35), (level, 100, 255, 0),
                                (smooth, 128, 255, 0)):
        assert step(step(initial, x), y) != step(step(initial, y), x)
        data = bytes([x, x, y, x, y, y])
        edits = [(0, 0, b''), (1, 1, data[:2]), (0, 5, data[:5]),
                 (3, 6, b''), (0, 5, b''), (0, 0, data), (0, 6, data[::-1])]
        for capacity in (8, 11):
            run(step, initial, data, capacity, edits)
    run(lexer, 0, b'', 0, [(0, 0, b'')])
    run(lexer, 0, b'a' * 100, 102,
        [(1, 1, b'#'), (98, 98, b'!'), (10, 11, b''), (88, 89, b''), (2, 2, b'X')])
    # The newline is the first aligned state. Test either side of each probe.
    for k in (1, 4, 5, 6, 20, 21, 22, 84, 85, 86):
        data = b'#' + b'a' * (k - 1) + b'\n' + b'z' * 400
        _, counts = run(lexer, 0, data, 500, [(0, 1, b'a')])
        hit = next(p for p in (1, 5, 21, 85, 341) if p >= k)
        assert counts[-1].calls == 1 + hit


def main():
    boundaries()
    print('case method edits put raw_move state_move calls export writes reads seeds peeks probes moves scans')
    for name, step, initial, data, edits in cases():
        setup, counts = run(step, initial, data, 4160, edits)
        if name == 'text':
            print('setup per method', setup, 'writes', setup.writes())
        for method, c in zip(('dense', 'flat', 'rescan', 'gap'), counts):
            print(name, method, len(edits), c.put, c.raw_move, c.state_move,
                  c.calls, c.export, c.writes(), c.reads(), c.seeds, c.peeks,
                  c.probes, c.moves, c.scans)


if __name__ == '__main__':
    main()
