"""Independent transfer test for observed integer decisions in changing pipelines."""

from collections import Counter


class _Record:
    """Pass an already probed prefix to the stage, then record fresh reads."""

    __slots__ = ("reader", "trace", "work", "n", "limit")

    def __init__(self, reader, trace, work, limit):
        self.reader, self.trace, self.work = reader, trace, work
        self.n, self.limit = 0, limit

    def _take(self, method, args):
        i = self.n
        self.n += 1
        if i < len(self.trace):
            op, parameters, result = self.trace[i]
            assert method == op and args == parameters
            self.work["prefix"] += 1
            return result
        result = getattr(self.reader, method)(*args)
        if i < self.limit:
            self.trace.append((method, args, result))
            self.work["records"] += 1
        return result

    def get(self, i):
        return self._take("get", (i,))

    def ge(self, i, cutoff):
        return self._take("ge", (i, cutoff))

    def bucket(self, i, width, origin=0):
        return self._take("bucket", (i, width, origin))


class TwoBack:
    """Wrap one deterministic stage. Use a separate instance per stage and graph."""

    __slots__ = ("stage", "work", "limit", "previous", "older", "misses",
                 "enabled", "skip", "delay")

    def __init__(self, stage, work, limit=8):
        self.stage, self.work, self.limit = stage, work, limit
        self.previous = self.older = None
        self.misses = 0
        self.enabled = True
        self.skip, self.delay = 0, 4
        work["wrappers"] += 1

    def __call__(self, reader):
        w = self.work
        if not self.enabled or self.skip:
            if self.skip:
                self.skip -= 1
            w["bypass"] += 1
            return self.stage(reader)
        if self.older is None:
            prefix = []
        else:
            trace, answer = self.older
            for i, (op, args, expected) in enumerate(trace):
                actual = getattr(reader, op)(*args)
                w["probes"] += 1
                if actual != expected:
                    prefix = trace[:i]
                    prefix.append((op, args, actual))
                    w["copies"] += i
                    w["records"] += 1
                    w["miss"] += 1
                    self.misses += 1
                    break
            else:
                self.older, self.previous = self.previous, self.older
                self.misses, self.delay = 0, 4
                w["hits"] += 1
                return answer

        tap = _Record(reader, prefix, w, self.limit)
        answer = self.stage(tap)
        if tap.n > self.limit:
            self.older = self.previous = None
            self.enabled = False
            w["disabled"] += 1
        elif self.misses >= 2:
            # Retest periodically. A stream of new values can start oscillating.
            self.older = self.previous = None
            self.skip, self.delay = self.delay, min(64, 4 * self.delay)
            self.misses = 0
            w["rests"] += 1
        else:
            self.older, self.previous = self.previous, (prefix, answer)
            w["saves"] += 1
        return answer

    def retained(self):
        return sum(len(pair[0]) for pair in (self.previous, self.older) if pair)


# A map preview counts shoreline crossings on profiles of 6-bit elevations.
WIDTH = 128
LEVELS = 64
COUNT = 128
STEPS = 48


def crossings(profile, level, work):
    work["bodies"] += 1
    work["segments"] += len(profile) - 1
    below = profile[0] <= level
    changes = 0
    for i in range(1, len(profile)):
        current = profile[i] <= level
        changes += current != below
        below = current
    return changes


def table(profile, work):
    # Each adjacent pair crosses exactly on [lower, higher).
    diff = [0] * LEVELS
    for i in range(1, len(profile)):
        a, b = profile[i - 1], profile[i]
        if a > b:
            a, b = b, a
        diff[a] += 1
        diff[b] -= 1
    work["segments"] += len(profile) - 1
    work["increments"] += 2 * (len(profile) - 1)
    for i in range(1, LEVELS):
        diff[i] += diff[i - 1]
    work["prefix_adds"] += LEVELS - 1
    work["table_slots"] += LEVELS
    return diff


def stages(profiles, origins, work, remember):
    result = []
    for line, origin in zip(profiles, origins):
        def stage(r, line=line, origin=origin):
            return crossings(line, r.bucket(0, WIDTH, origin), work)
        result.append(TwoBack(stage, work) if remember else stage)
    return result


class Values:
    def __init__(self, values):
        self.v = values

    def get(self, i):
        return self.v[i]

    def ge(self, i, cutoff):
        return self.v[i] >= cutoff

    def bucket(self, i, width, origin=0):
        return (self.v[i] - origin) // width


class Control:
    """Fused direct scan, or a static calendar for the shared quantization width."""

    def __init__(self, start, profiles, origins, work, mode):
        self.w, self.lines, self.origins = work, profiles, origins
        self.v = [start] + [0] * len(origins)
        self.reader = Values(self.v)
        self.ids = range(1, len(self.v))
        self.groups = {}
        if mode != "full":
            for i, origin in enumerate(origins, 1):
                self.groups.setdefault(origin % WIDTH, []).append(i)
            work["calendar_ids"] += len(origins)
            work["residues"] += len(self.groups)
        self.tables = [table(p, work) for p in profiles] if mode == "table" else []
        self.wrapped = stages(profiles, origins, work, True) if mode == "two" else []
        self.evaluate(self.ids)

    def changed(self, a, b):
        lo, hi = sorted((a, b))
        if not self.groups or hi - lo >= WIDTH:
            yield from self.ids
        elif hi - lo < len(self.groups):
            self.w["residue_tests"] += hi - lo
            for k in range(lo + 1, hi + 1):
                yield from self.groups.get(k % WIDTH, ())
        else:
            self.w["residue_tests"] += len(self.groups)
            for r, ids in self.groups.items():
                if (lo - r) // WIDTH != (hi - r) // WIDTH:
                    yield from ids

    def evaluate(self, ids):
        for i in ids:
            self.w["cells"] += 1
            j = i - 1
            if self.wrapped:
                self.v[i] = self.wrapped[j](self.reader)
            else:
                q = (self.v[0] - self.origins[j]) // WIDTH
                if self.tables:
                    self.w["lookups"] += 1
                    self.v[i] = self.tables[j][q] if 0 <= q < LEVELS else 0
                else:
                    self.v[i] = crossings(self.lines[j], q, self.w)

    def apply(self, edits, requests):
        self.w["source_checks"] += len(edits)
        if 0 in edits and edits[0] != self.v[0]:
            old, self.v[0] = self.v[0], edits[0]
            self.evaluate(self.changed(old, self.v[0]))
        self.w["returned"] += len(requests)
        return tuple(self.v[k] for k in requests)


def inputs():
    center = 32 * WIDTH
    t = range(1, STEPS + 1)
    terrace = tuple(0 if i % 8 == 0 else WIDTH // 2 for i in range(COUNT))
    spread = tuple(range(COUNT))
    yield "scrub", terrace, center - 1, [center + (i if i % 2 else -i) for i in t]
    yield "slow", spread, center, [center + i for i in t]
    yield "coarse", spread, 4 * WIDTH, [(4 + i) * WIDTH for i in t]
    # Start with new bands, then alternate. Raw levels still never repeat.
    half = tuple(i % 64 for i in range(COUNT))
    yield "shift", half, 4 * WIDTH + 64, [
        (4 + i if i <= 3 else 6 + i % 2) * WIDTH + 64 + i for i in t]


def exercise(case, profiles, method, target, detail, expected):
    name, origins, start, updates = case
    w = Counter()
    external = method.startswith("pipeline/")
    if external:
        callbacks = stages(profiles, origins, w, method.endswith("+two"))
        mode = method.split("/")[1].split("+")[0]
        engine = target((start,), callbacks, mode)
        wrappers = [f for f in callbacks if isinstance(f, TwoBack)]
    else:
        engine = Control(start, profiles, origins, w, method)
        wrappers = engine.wrapped

    initial = w + engine.work if external else w.copy()
    cold_size = engine.retained() if external else ()
    frames, replies = [], []
    reverse = tuple(range(COUNT, 0, -1))
    for i, datum in enumerate([start] + updates):
        duplicate = 1 + (i * 17) % COUNT
        ids = () if i % 12 == 7 else (duplicate, 0) + reverse + (duplicate,)
        edits = {0: datum} if i else {}
        answer = engine.apply(edits, ids)
        assert type(answer) is tuple and all(type(x) is int for x in answer)
        state = tuple(engine.v)
        assert answer == tuple(state[k] for k in ids)
        assert edits == ({0: datum} if i else {})
        if expected is not None:
            assert state == expected[0][i] and answer == expected[1][i]
        frames.append(state)
        replies.append(answer)
    retained = engine.retained() if external else ()
    trace_size = sum(item.retained() for item in wrappers)
    raw = engine.work.copy() if external else Counter()
    total = w + raw
    later = total - initial
    del engine
    if expected is not None:
        assert replies == expected[1]
    assert sum(map(len, replies)) == total["returned"]
    assert total["cells"] + total["calls"] == (total["bodies"] + total["hits"]
                                               + total["lookups"])
    print(name, method, initial["segments"], later["segments"], total["segments"],
          total["returned"], total["hits"], total["miss"], trace_size)
    if detail:
        print("  build", dict(initial), cold_size)
        print("  after", dict(later), retained)
    return (frames, replies), raw


def choose(r):
    k = r.bucket(0, 3, -2)
    return r.get(1 if r.ge(3, k) else 2)


class Log(Values):
    def __init__(self, values):
        super().__init__(values)
        self.log = []

    def get(self, i):
        self.log.append(("get", i))
        return super().get(i)

    def ge(self, i, cutoff):
        self.log.append(("ge", i, cutoff))
        return super().ge(i, cutoff)

    def bucket(self, i, width, origin=0):
        self.log.append(("bucket", i, width, origin))
        return super().bucket(i, width, origin)


def checks(target):
    from itertools import product

    options = ((0, 5, 5, 0), (-1, 8, 5, -1), (-1, 5, 9, -1),
               (1, 7, 6, 1), (-6, 5, 6, -2))
    count = 0
    for stream in product(options, repeat=5):
        replay = TwoBack(choose, Counter())
        for source in stream:
            a, b = Log(source), Log(source)
            assert choose(a) == replay(b) and a.log == b.log
        count += 1
    long = TwoBack(lambda r: sum(r.get(0) for _ in range(10)), Counter())
    assert long(Values([-2])) == -20 and not long.enabled and not long.retained()
    assert long(Values([3])) == 30
    constant = TwoBack(lambda r: 0, Counter())
    assert [constant(Values([])) for _ in range(5)] == [0] * 5
    assert constant.work["hits"] == 3
    print("Passed", count, "five-call traces, reader order, empty and overflow checks")
    if target is None:
        return
    stages = (choose, lambda r: r.bucket(4, 3, -1) + int(r.ge(0, r.get(4))))
    for mode in ("direct", "readers", "test", "indexed", "adaptive"):
        plain = target(options[0], stages, mode)
        memo = target(options[0], [TwoBack(f, Counter()) for f in stages], mode)
        saved = []
        for i, data in enumerate(options * 12):
            edits = dict(reversed(list(enumerate(data))))
            ids = (5, 4, 5, 1) if i % 7 else ()
            level = (data[0] + 2) // 3
            value = data[1] if data[3] >= level else data[2]
            state = data + (value, (value + 1) // 3 + int(data[0] >= value))
            want = tuple(state[j] for j in ids)
            direct = plain.apply(edits, ids)
            result = memo.apply(edits, ids)
            assert direct == result == want and tuple(memo.v) == tuple(plain.v) == state
            assert memo.work == plain.work and memo.retained() == plain.retained()
            saved.append((result, want))
            edits.clear()
        del plain, memo
        assert all(reply == want for reply, want in saved)
    print("Passed five pipeline modes on simultaneous edits and changing branches")


def main():
    from argparse import ArgumentParser
    from importlib.util import module_from_spec, spec_from_file_location
    from random import Random

    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--target", help="Optional path to the inspected experiment.py")
    parser.add_argument("--detail", action="store_true", help="Show all work counters")
    args = parser.parse_args()
    target = None
    methods = ["full", "calendar", "two", "table"]
    if args.target:
        spec = spec_from_file_location("observed_pipeline", args.target)
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        target = module.Pipeline
        methods += ["pipeline/" + m for m in ("test", "indexed", "indexed+two", "adaptive")]

    rng = Random(18)
    profiles = [tuple(rng.randrange(LEVELS) for _ in range(65)) for _ in range(COUNT)]
    checks(target)
    print("case method setup_segments update_segments total_segments ints hits misses kept_reads")
    for case in inputs():
        assert len(set([case[2]] + case[3])) == STEPS + 1
        truth = None
        for label in methods:
            result, raw = exercise(case, profiles, label, target, args.detail, truth)
            if truth is None:
                truth = result
            if label == "pipeline/indexed":
                indexed = raw
            if label == "pipeline/indexed+two":
                assert raw == indexed
    print("Every intermediate state, ordered reply and retained answer matched.")


if __name__ == "__main__":
    main()
