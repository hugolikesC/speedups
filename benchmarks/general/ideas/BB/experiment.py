"""Exact prefix requests over ordered consumers of shared branch decisions."""

from dataclasses import dataclass


@dataclass
class Work:
    keys: int = 0
    builds: int = 0
    scans: int = 0
    tests: int = 0
    bounds: int = 0
    pushes: int = 0
    pops: int = 0
    held: int = 0
    bypass: int = 0
    peak: int = 0


class Direct:
    """Share the decision once per active group, rebuild every output."""

    def __init__(self, owners, key, build):
        self.owners, self.key, self.build = owners, key, build
        self.work = Work()

    def apply(self, x, n):
        tags = {}
        out = []
        for i in range(n):
            group = self.owners[i]
            if group not in tags:
                tags[group] = self.key(group, x)
            out.append(self._value(i, tags[group]))
        self.work.keys += len(tags)
        self.work.scans += n
        return tuple(out)

    def _value(self, i, tag):
        self.work.builds += 1
        return self.build(i, tag)


class Slots(Direct):
    """One retained value and integer tag per slot, checked individually."""

    def __init__(self, owners, key, build):
        super().__init__(owners, key, build)
        self.tags = [None] * len(owners)
        self.values = [None] * len(owners)

    def _value(self, i, tag):
        self.work.tests += 1
        if self.tags[i] != tag:
            self.values[i] = super()._value(i, tag)
            self.tags[i] = tag
        return self.values[i]


class Runs(Direct):
    """Per group, certify cached values in runs of equal decision tags."""

    defer = False

    def __init__(self, owners, key, build):
        super().__init__(owners, key, build)
        positions = {}
        for i, group in enumerate(owners):
            positions.setdefault(group, []).append(i)
        # Dict order is order of first occurrence, even for interleaved groups.
        self.groups = [(g, pos, []) for g, pos in positions.items()]
        self.values = [None] * len(owners)
        self.pending = set()

    def _inside(self, pos, rank, n):
        self.work.bounds += 1
        return pos[rank] < n

    def _refresh(self, pos, stack, tag, n, may_defer):
        """Return False only for a complete miss declined before any change."""
        rank = 0
        while True:
            if stack:
                end, previous = stack[-1]
                self.work.tests += 1
                if previous == tag:
                    # Keep this run, absorbing all earlier repaired positions,
                    # unless at least one later position is also requested.
                    if end == len(pos) or not self._inside(pos, end, n):
                        return True
                    rank = end
                    stack.pop()
                    self.work.pops += 1
                    continue
                if may_defer and rank == 0 and len(stack) == 1:
                    return False
            else:
                end = len(pos)  # cold suffix

            while rank < end and self._inside(pos, rank, n):
                i = pos[rank]
                self.values[i] = self._value(i, tag)
                rank += 1
            if not stack or rank < end:
                # A partly overwritten run keeps its end and untouched tail.
                stack.append((rank, tag))
                self.work.pushes += 1
                self.work.peak = max(self.work.peak, self.work.pushes - self.work.pops)
                return True
            stack.pop()
            self.work.pops += 1

    def apply(self, x, n):
        if n == 0:
            return ()
        held = []
        for group, pos, stack in self.groups:
            if not self._inside(pos, 0, n):
                break
            self.work.keys += 1
            tag = self.key(group, x)
            may_defer = self.defer and group not in self.pending
            if not self._refresh(pos, stack, tag, n, may_defer):
                self.pending.add(group)
                held.append((pos, tag))
                self.work.held += 1
            elif self.defer:
                self.pending.discard(group)

        out = self.values[:n]
        for pos, tag in held:
            for i in pos:
                self.work.bounds += 1
                if i >= n:
                    break
                out[i] = self._value(i, tag)
                self.work.bypass += 1
        return tuple(out)


class Guarded(Runs):
    """Serve one conflicting group request without displacing its sole run."""

    defer = True


def discount(region, context):
    national, local = context
    if national or (local & (1 << region)):
        return 500 + 50 * region
    return 0


def charge(i, basis_points):
    cents = 250 + 37 * i
    return (cents * (10000 - basis_points) + 5000) // 10000


def columns(font, pixels):
    return max(1, (pixels - 12) // (7 + font))


def wrap(i, width):
    text = "Row " + str(i) + " " + "sample text " * (2 + i % 5)
    return tuple(text[j:j + width] for j in range(0, len(text), width))


def service(line, water):
    return int(water >= 10 + line) + int(water >= 18 + line)


def itinerary(i, mode):
    if mode == 2:
        return ()
    if mode == 1:
        return (i, 5000 + i, 7000 + i, 9000 + i)
    return (i, 9000 + i)


def cases():
    bills = []
    for t in range(12):
        bills.extend([((True, 0), 2048), ((False, 255), 1536),
                      ((False, 255 ^ (1 << (t % 8))), 64 + 8 * t),
                      ((True, 0), 2048)])
    yield "invoices", 2048, 8, discount, charge, bills

    sizes = [768, 128, 480, 768, 256, 320, 640, 768]
    pixels = [320, 321, 322, 325, 326, 321, 324, 320]
    yield "wrapping", 768, 6, columns, wrap, list(zip(pixels, sizes)) * 4

    flood = [(8, 1024), (13, 512), (21, 64), (18, 256), (10, 800), (9, 1024)]
    yield "transit", 1024, 4, service, itinerary, flood * 4

    def identity(group, x):
        return x

    def add(i, tag):
        return i + tag

    yield "churn", 256, 4, identity, add, [(t % 2, 256) for t in range(18)]
    yield "pairs", 256, 4, identity, add, [(t // 2, 256) for t in range(16)]
    yield "singletons", 128, 128, identity, add, [(t % 2, 128) for t in range(6)]
    stairs = [(n % 2, n) for n in range(64, 0, -1)] + [(0, 64)]
    yield "staircase", 64, 1, identity, add, stairs


def main():
    print("case method requests items keys builds scans tests bounds pushes pops held bypass peak_runs")
    for name, size, groups, key, build, trace in cases():
        owners = tuple(i % groups for i in range(size))
        expected = None
        for method in (Direct, Slots, Runs, Guarded):
            engine = method(owners, key, build)
            answers = []
            for x, n in trace:
                answers.append(engine.apply(x, n))
            w = engine.work
            del engine
            if expected is None:
                expected = answers
            else:
                assert answers == expected
            print(name, method.__name__, len(trace), sum(map(len, answers)),
                  w.keys, w.builds, w.scans, w.tests, w.bounds, w.pushes, w.pops,
                  w.held, w.bypass, w.peak)


if __name__ == "__main__":
    main()
