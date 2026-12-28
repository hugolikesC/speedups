"""Skip operations whose writes cannot affect the requested outputs."""


def mask(slots):
    if type(slots) is range and slots.step == 1:
        return ((1 << len(slots)) - 1) << slots.start if slots else 0
    bits = 0
    for i in slots:
        bits |= 1 << i
    return bits


def direct(jobs, run):
    for job in jobs:
        run(job, None)


def demand(jobs, needed, writes, reads, run, *, limit=4, project=True):
    """Plan a suffix backwards, then replay the needed work in source order.

    The input sequence supports indexing. Masks describe output slots and
    dependencies on the state before each job. run(job, None) runs a whole
    job. A nonempty mask requests only those outputs. See idea.md for the
    effect contract. Returns counts of probes, saved spans and unprobed jobs
    executed in full.
    """
    n = len(jobs)
    i = right = n
    credit = limit
    spans = []
    while needed and i and credit != 0:
        i -= 1
        job = jobs[i]
        out = writes(job)
        hit = needed & out
        if credit is not None:
            credit -= 1
        if hit:
            ask = hit if project else out
            # Decline tiny reductions in a bounded pass. A complete row can
            # use the original loop and earns no extra probes.
            if limit is not None and ask != out:
                if 8 * (out ^ ask).bit_count() < out.bit_count():
                    ask = out
            needed = (needed ^ hit) | reads(job, ask)
            if ask == out:
                continue
        # Defer a whole run of untouched jobs as two indices. Discarded
        # jobs require no entry, even in a long consecutive run.
        # Fund the next probes only after dropping actual output work.
        if credit is not None:
            credit = min(2 * limit, credit + limit)
        if i + 1 < right:
            spans.append((i + 1, right, None))
        if hit:
            spans.append((i, i + 1, ask))
        right = i

    # A nonempty demand makes the unexamined prefix necessary in general.
    first = 0 if needed else i
    if first == 0 and right == n:
        direct(jobs, run)
    else:
        for j in range(first, right):
            run(jobs[j], None)
        for begin, end, subset in reversed(spans):
            if subset is None:
                for j in range(begin, end):
                    run(jobs[j], None)
            else:
                run(jobs[begin], subset)
    return n - i, len(spans), i if needed else 0


def _bits(bits):
    while bits:
        bit = bits & -bits
        yield bit.bit_length() - 1
        bits ^= bit


def selected(bits):
    """Use an ordinary range for a contiguous slice."""
    lo = (bits & -bits).bit_length() - 1
    hi = bits.bit_length()
    if hi - lo == bits.bit_count():
        return range(lo, hi)
    return _bits(bits)


# Everything below is demonstration code. Methods return output and work
# counts for the checks. The optimizer never sees the costs or the answers.
class Strip:
    """Composite a 64-pixel strip using 16 samples per pixel."""

    def __init__(self):
        self.values = [0] * 64

    def writes(self, job):
        a, b, blend, raw = job
        return ((1 << (b - a)) - 1) << a

    def reads(self, job, live):
        return live if job[2] else 0

    def run(self, job, subset):
        a, b, blend, raw = job
        pixels = self.values
        for i in range(a, b) if subset is None else selected(subset):
            k = (i - a) * 16
            value = sum(raw[k:k + 16]) // 16
            pixels[i] = (pixels[i] + value) // 2 if blend else value
        count = b - a if subset is None else subset.bit_count()
        return count, 16 * count


class Publish:
    """Escape fragments and assemble snapshots from earlier fragments."""

    def __init__(self):
        from html import escape

        self.escape = escape
        self.values = [""] * 16
        self.refs = self.joins = 0

    def writes(self, job):
        return 1 << job[0]

    def reads(self, job, live):
        source = job[1]
        if type(source) is str:
            return 0
        self.refs += len(source)
        return mask(source)

    def run(self, job, subset):
        dest, source = job
        if type(source) is str:
            self.values[dest] = self.escape(source)
            return 1, len(source)
        self.joins += len(source)
        result = "\n".join(self.values[i] for i in source)
        self.values[dest] = result
        return 1, len(result)


class Route:
    """Minimum costs across rows of exactly 64 lane tolls."""

    ALL = (1 << 64) - 1

    def __init__(self):
        self.values = [(i - 19) ** 2 for i in range(64)]
        self.buffer = [0] * 64

    def writes(self, job):
        return self.ALL

    def reads(self, job, live):
        return (live | (live >> 1) | (live << 1)) & self.ALL

    def run(self, job, subset):
        prev, out = self.values, self.buffer
        n = len(job)
        for i in range(n) if subset is None else selected(subset):
            left = prev[i - 1] if i else prev[i]
            right = prev[i + 1] if i + 1 < n else prev[i]
            out[i] = job[i] + min(left, prev[i], right)
        self.values, self.buffer = out, prev
        count = n if subset is None else subset.bit_count()
        return count, 3 * count


class Counter:
    """Cheap updates provide a control where planning can be wasteful."""

    def __init__(self):
        self.values = [0, 0]

    def writes(self, job):
        return 1 << job[0]

    def reads(self, job, live):
        return live

    def run(self, job, subset):
        self.values[job[0]] += job[1]
        return 1, 1


def examples():
    bands = [(0, 64, False), (0, 48, True), (12, 54, False), (16, 50, True),
             (0, 32, False), (8, 56, False), (20, 60, True), (0, 40, False),
             (8, 48, True), (24, 56, False)]
    layers = [(a, b, mix, bytes((17 * j + 13 * i + i // 19) % 256
                                for i in range(16 * (b - a))))
              for j, (a, b, mix) in enumerate(bands)]
    yield "strip", Strip, layers, range(64)
    yield "new base", Strip, layers + [layers[0]], range(64)
    blends = [(0, 64, True, layers[0][3])] * 10
    yield "one hole", Strip, blends, tuple(i for i in range(64) if i != 31)

    fragments = [(i, ("Feature %02d & <notes> " % i) * 13) for i in range(12)]
    fragments += [(12, (0, 1, 2)), (13, (0, 4, 5)), (14, (12, 13)),
                  (0, "Local & new " * 9), (1, "Opening <times> " * 11),
                  (2, "Local tours " * 8), (12, (0, 1, 2)), (14, (12, 13)),
                  (15, (8, 9, 10))]
    yield "publish", Publish, fragments, (14, 12, 14)

    tolls = [tuple((7 * i + 11 * j + i * j) % 29 for i in range(64))
             for j in range(15)]
    yield "route", Route, tolls, (31,)
    yield "all lanes", Route, tolls, range(64)

    live = [(0, i) for i in range(1, 5)]
    dead = [(1, i) for i in range(1, 21)]
    yield "dry end", Counter, dead + live, (0,)
    yield "cheap", Counter, live + dead, (0,)


def trial(kind, jobs, outputs, mode):
    state = kind()
    calls = slots = work = partial = scattered = 0

    def invoke(job, subset):
        nonlocal calls, slots, work, partial, scattered
        calls += 1
        if subset is not None:
            partial += 1
            if subset & (subset + (subset & -subset)):
                scattered += subset.bit_count()
        count, cost = state.run(job, subset)
        slots += count
        work += cost

    if mode == "direct":
        direct(jobs, invoke)
        probes, saved, prefix = 0, 0, len(jobs)
    else:
        probes, saved, prefix = demand(
            jobs, mask(outputs), state.writes, state.reads, invoke,
            limit=4 if mode == "bounded" else None, project=mode != "whole")
    answer = tuple(state.values[i] for i in outputs)
    return answer, (calls, slots, work, probes, calls - prefix, saved,
                    partial, scattered, getattr(state, "refs", 0),
                    getattr(state, "joins", 0))


def main():
    print("case       strategy   jobs slots units writes reads spans parts bits mrefs joins")
    for name, kind, jobs, outputs in examples():
        for mode in ("direct", "whole", "unbounded", "bounded"):
            answer, counts = trial(kind, jobs, outputs, mode)
            if mode == "direct":
                expected = answer
            elif answer != expected:
                raise AssertionError((name, mode, "result mismatch"))
            print(f"{name:10} {mode:9} " + " ".join(f"{v:5}" for v in counts))
    print("All requested outputs match, including order and duplicates.")


if __name__ == "__main__":
    main()
