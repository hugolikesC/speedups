"""Budgeted backward demand analysis on pure finite-slot programs."""

from dataclasses import dataclass


@dataclass
class Counts:
    calls: int = 0        # executed operations
    units: int = 0        # operation-specific payload work
    panels: int = 0
    probes: int = 0       # may-write mask constructions and tests
    kept: int = 0         # input masks computed and operations stacked
    dropped: int = 0      # prefix operations omitted without inspection
    peak: int = 0         # maximum number of stacked operations


def direct(initial, steps, outputs):
    state = list(initial)
    counts = Counts()
    for op in steps:
        counts.calls += 1
        counts.units += op.apply(state)
    return tuple(state[i] for i in outputs), counts


def demand(initial, steps, outputs, panel=128, divisor=8, *, cap_probes=False):
    """Use exact backward liveness within each panel, with a retained-step cap."""
    if not outputs:
        return (), Counts(dropped=len(steps))
    if min(panel, len(steps)) < divisor:
        return direct(initial, steps, outputs)

    state = list(initial)
    counts = Counts()
    full = (1 << len(state)) - 1
    wanted = 0
    for index in outputs:
        wanted |= 1 << index

    for start in range(0, len(steps), panel):
        stop = min(start + panel, len(steps))
        live = wanted if stop == len(steps) else full
        limit = (stop - start) // divisor
        # The probe-limited control charges even a successful elimination.
        floor = stop - limit if cap_probes else start
        stack = []
        pos = stop
        while pos > floor and live and len(stack) < limit:
            pos -= 1
            op = steps[pos]
            writes = op.writes()
            counts.probes += 1
            if writes & live:
                live = op.before(live, writes)
                counts.kept += 1
                stack.append(op)

        counts.panels += 1
        counts.peak = max(counts.peak, len(stack))
        if not live:
            counts.dropped += pos - start
            pos = start
        for i in range(start, pos):
            counts.calls += 1
            counts.units += steps[i].apply(state)
        for op in reversed(stack):
            counts.calls += 1
            counts.units += op.apply(state)

    return tuple(state[i] for i in outputs), counts


@dataclass(frozen=True)
class Paint:
    """Constant grayscale over a row segment, with integer source opacity."""
    left: int
    right: int
    gray: int
    alpha: int

    def writes(self):
        return ((1 << (self.right - self.left)) - 1) << self.left

    def before(self, live, writes):
        return live & ~writes if self.alpha == 255 else live

    def apply(self, state):
        a = self.alpha
        for i in range(self.left, self.right):
            if a == 255:
                state[i] = self.gray
            else:
                state[i] = (a * self.gray + (255 - a) * state[i] + 127) // 255
        return self.right - self.left


@dataclass(frozen=True)
class Stock:
    """Replace a physical count, or transfer if sufficient stock exists."""
    dest: int
    amount: int
    source: int | None = None

    def writes(self):
        mask = 1 << self.dest
        return mask if self.source is None else mask | (1 << self.source)

    def before(self, live, writes):
        if self.source is None:
            return live & ~writes
        return live | writes

    def apply(self, state):
        if self.source is None:
            state[self.dest] = self.amount
            return 1
        available = state[self.source]
        if available < self.amount:
            return 1
        state[self.source] = available - self.amount
        state[self.dest] += self.amount
        return 4  # two bin reads and two writes


@dataclass(frozen=True)
class Smooth:
    """Create an immutable series by averaging each sample with a lag."""
    dest: int
    source: int
    lag: int

    def writes(self):
        return 1 << self.dest

    def before(self, live, writes):
        return (live & ~writes) | (1 << self.source)

    def apply(self, state):
        x = state[self.source]
        state[self.dest] = tuple((v + x[max(0, i - self.lag)]) // 2
                                 for i, v in enumerate(x))
        return len(x)


def examples():
    pixels = tuple(range(32))
    frame = tuple(range(32))
    layers = tuple(Paint(i % 16, i % 16 + 16, (37 * i) % 256, 128)
                   for i in range(512))
    yield 'blend-only', pixels, layers, frame
    buried = list(layers)
    # Three redraws followed by a long tail of translucent annotations.
    for pos in (123, 251, 379):
        buried[pos] = Paint(0, 32, pos % 256, 255)
    yield 'redraws', pixels, tuple(buried), frame

    initial = tuple(range(8))
    bins = tuple(range(8))
    moves = tuple(Stock((i + 1) % 8, i % 5 + 1, i % 8) for i in range(116))
    counts = tuple(Stock(i, 10 + i) for i in range(8))
    yield 'stocktake', initial, moves + counts + moves[:4], bins
    yield 'transfers', initial, moves + moves[:12], bins

    series = tuple(tuple((i * 11 + j * j) % 97 for j in range(64))
                   for i in range(16))
    data = series + ((0,) * 64,) * 48
    pipeline = tuple(Smooth(i + 16, i, 1 << (i // 16)) for i in range(48))
    yield 'two-series', data, pipeline, (63, 48, 63)
    yield 'all-series', data, pipeline, tuple(range(48, 64))


def verify():
    print('case mode calls units panels probes kept dropped peak')
    for name, initial, steps, outputs in examples():
        n = len(steps)
        result, base = direct(initial, steps, outputs)
        print(name, 'direct', base.calls, base.units, 0, 0, 0, 0, 0)
        modes = (('full', n, 1), ('visits', 128, 8),
                 ('single', n, 8), ('panels', 128, 8))
        for mode, panel, divisor in modes:
            answer, c = demand(initial, steps, outputs, panel, divisor,
                               cap_probes=(mode == 'visits'))
            assert answer == result
            assert c.calls + c.probes + c.dropped == n + c.kept
            assert c.kept <= n // divisor
            print(name, mode, c.calls, c.units, c.panels, c.probes,
                  c.kept, c.dropped, c.peak)


if __name__ == '__main__':
    verify()
