"""Reuse consecutive immutable map results, probing sparsely after a miss."""

from dataclasses import dataclass
from itertools import count


def direct(build, plan, pages):
    return tuple(build(plan, i, page) for i, page in enumerate(pages))


def _runs(old, pages, stride, phase):
    """Find disjoint, maximal matches in the common positional prefix."""
    n = min(len(old), len(pages))
    if not n:
        return [], 0
    i = phase % min(n, stride)
    fence = probes = 0
    runs = []
    while i < n:
        probes += 1
        if old[i] is pages[i]:
            lo, hi = i, i + 1
            # Recover the skipped part up to the last known mismatch.
            while lo > fence:
                probes += 1
                if old[lo - 1] is not pages[lo - 1]:
                    break
                lo -= 1
            while hi < n:
                probes += 1
                if old[hi] is not pages[hi]:
                    break
                hi += 1
            runs.append((lo, hi))
            i = hi
        # Here i is a confirmed mismatch or the end of the prefix.
        fence = i + 1
        i += stride
    return runs, probes


def _assemble(build, plan, pages, previous, runs):
    first = 0
    for lo, hi in runs:
        for i in range(first, lo):
            yield build(plan, i, pages[i])
        for i in range(lo, hi):
            yield previous[i]
        first = hi
    for i in range(first, len(pages)):
        yield build(plan, i, pages[i])


@dataclass
class Counts:
    plan_tests: int = 0
    root_tests: int = 0
    probes: int = 0
    runs: int = 0
    emitted: int = 0
    saves: int = 0


class Reuse:
    """One predecessor per pure build(plan, position, immutable_page)."""

    def __init__(self, build, stride=16):
        if type(stride) is not int or stride < 1:
            raise ValueError("stride must be a positive integer")
        self.build = build
        self.stride = stride
        self.last = None
        self.phase = 0
        self.counts = Counts()

    def run(self, plan, pages):
        c = self.counts
        runs = []
        old = self.last
        if old is not None:
            c.plan_tests += 1
            if plan is old[0]:
                c.root_tests += 1
                if pages is old[1]:
                    return old[2]
                runs, probes = _runs(old[1], pages, self.stride, self.phase)
                self.phase = (self.phase + 1) % self.stride
                c.probes += probes
                c.runs += len(runs)

        if not runs:
            result = direct(self.build, plan, pages)
            c.emitted += len(pages)
        elif len(pages) == len(old[1]) and runs[0] == (0, len(pages)):
            result = old[2]
        else:
            result = tuple(_assemble(self.build, plan, pages, old[2], runs))
            c.emitted += len(pages)
        self.last = (plan, pages, result)
        c.saves += 1
        return result


# Three one-pass kernels. Each consumes every element of the supplied page.
def wrap(plan, i, words):
    width = 24 + 8 * plan[0]
    lines = []
    line = str(i)
    for word in words:
        if len(line) + 1 + len(word) > width:
            lines.append(line)
            line = word
        else:
            line += " " + word
    return tuple(lines + [line])


def histogram(plan, i, tile):
    bins = [0] * (16 << plan[0])
    for sample in tile:
        bins[sample >> (8 - plan[0])] += 1
    return tuple(bins)


def merge(plan, i, intervals):
    gap = plan[0]
    result = []
    for start, end in intervals:
        if result and start <= result[-1][1] + gap:
            a, b = result[-1]
            result[-1] = (a, max(b, end))
        else:
            result.append((start, end))
    return tuple(result)


def words(v):
    return (str(v),) + tuple("x" * (1 + (v + j) % 9) for j in range(23))


def tile(v):
    return tuple((v + 47 * j) % 4096 for j in range(64))


def calendar(v):
    return tuple((v + 5*j, v + 5*j + 1 + (v + 3*j) % 8) for j in range(20))


def jobs(page, case):
    serial = count()
    plan = (0,)
    pages = tuple(page(next(serial)) for _ in range(96))
    yield plan, pages
    if case == "switch":
        for _ in range(4):
            yield plan, pages
        for _ in range(4):
            pages = tuple(p for p in pages)
            yield plan, pages
        for _ in range(8):
            pages = tuple(page(next(serial)) for _ in pages)
            yield plan, pages
        for _ in range(4):
            yield plan, pages
        for at in (16, 32, 48, 64) * 2:
            patch = tuple(page(next(serial)) for _ in range(16))
            pages = pages[:at] + patch + pages[at + 16:]
            yield plan, pages
        plan = (1,)
        yield plan, pages
        for _ in range(2):
            pages = tuple(p for p in pages)
            yield plan, pages
    else:
        for t in range(16):
            if case == "cold":
                pages = tuple(page(next(serial)) for _ in pages)
            elif case == "aligned":
                # Change exactly the probes made by stride 16 on this trace.
                pages = tuple(page(next(serial)) if j % 16 == t else p
                              for j, p in enumerate(pages))
            elif case == "repack":
                pages = tuple(p for p in pages)
            else:
                raise ValueError(case)
            yield plan, pages


class Meter:
    def __init__(self, build):
        self.build = build
        self.calls = self.visits = 0

    def __call__(self, plan, i, page):
        self.calls += 1
        self.visits += len(page)
        return self.build(plan, i, page)


def compare(build, page, case):
    baseline = Meter(build)
    dense = Reuse(Meter(build), 1)
    sparse = Reuse(Meter(build), 16)
    total = 0
    for plan, pages in jobs(page, case):
        total += 1
        expected = direct(baseline, plan, pages)
        for engine in (dense, sparse):
            actual = engine.run(plan, pages)
            assert actual == expected
    print(case, build.__name__, total, "direct", baseline.calls, baseline.visits,
          0, 0, 0, 0, baseline.calls, 0)
    for engine in (dense, sparse):
        c = engine.counts
        print(case, build.__name__, total, engine.stride,
              engine.build.calls, engine.build.visits, c.plan_tests,
              c.root_tests, c.probes, c.runs, c.emitted, c.saves)


def main():
    print("case kernel jobs stride calls visits plans roots probes runs slots saves")
    for case in ("switch", "repack", "cold", "aligned"):
        for build, page in ((wrap, words), (histogram, tile), (merge, calendar)):
            compare(build, page, case)


if __name__ == "__main__":
    main()
