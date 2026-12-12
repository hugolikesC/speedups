"""Validate each stream and answer its demands from a fresh memo per frame."""
import re

from workload import cases, timetable


def _require(ok, reason):
    if not ok:
        raise AssertionError(reason)


def _value(v):
    return (v is None or (type(v) is int and -10**18 <= v <= 10**18)
            or (type(v) in (str, bytes) and len(v) <= 2048))


def _index(i, limit):
    return type(i) is int and 0 <= i < limit


class _Frame:
    def __init__(self, inputs, compute):
        self.inputs = inputs
        self.compute = compute
        self.memo = {}
        self.reads = self.asks = 0

    def read(self, i):
        _require(_index(i, len(self.inputs)), "invalid input read")
        self.reads += 1
        return self.inputs[i]

    def resolve(self, q, depth=1):
        _require(depth <= 24, "too many nested calls")
        if q in self.memo:
            value, height = self.memo[q]
            # A cached subtree can be reached later from a deeper parent.
            _require(depth - 1 + height <= 24, "cached path exceeds nesting limit")
            return value, height
        height = 1

        def ask(p):
            nonlocal height
            _require(_index(p, q), "child must be a lower numbered question")
            self.asks += 1
            value, child_height = self.resolve(p, depth + 1)
            height = max(height, 1 + child_height)
            return value

        answer = self.compute(q, self.read, ask)
        _require(_value(answer), "invalid computed value")
        self.memo[q] = answer, height
        return answer, height


def replay(sample, *, stats=None):
    """Return ordered result tuples. Optional counts describe this per-frame traversal."""
    _require(type(sample) is tuple and len(sample) == 4, "invalid sample")
    initial, count, compute, frames = sample
    _require(type(initial) is tuple and 60 <= len(initial) <= 800
             and all(map(_value, initial)), "invalid inputs")
    _require(type(count) is int and 150 <= count <= 2000 and callable(compute),
             "invalid question count or callback")
    _require(type(frames) is list and 60 <= len(frames) <= 160, "invalid frame count")
    inputs, answers = list(initial), []
    requests = pairs = reads = asks = max_depth = 0
    for frame in frames:
        _require(type(frame) is tuple and len(frame) == 2, "invalid frame")
        edits, demand = frame
        _require(type(edits) is dict, "expected an edit dictionary")
        for i, v in edits.items():
            _require(_index(i, len(inputs)) and _value(v), "invalid edit")
            inputs[i] = v
        _require(type(demand) is tuple and len(demand) <= 200
                 and all(_index(q, count) for q in demand), "invalid requests")
        current = _Frame(inputs, compute)
        answers.append(tuple(current.resolve(q)[0] for q in demand))
        requests += len(demand)
        pairs += len(current.memo)
        reads += current.reads
        asks += current.asks
        max_depth = max(max_depth, max((h for _, h in current.memo.values()), default=0))
    _require(2000 <= requests <= 20_000, "invalid total request count")
    if stats is not None:
        stats.update(requests=requests, pairs=pairs, reads=reads, asks=asks, max_depth=max_depth)
    return answers


def _typed(values):
    # Check type before value, including when comparing bytes and str under -bb.
    return tuple((type(v), v) for v in values)


def _signature(sample, answers):
    initial, count, _, frames = sample
    edits = tuple((tuple(d), _typed(d.values()), qs) for d, qs in frames)
    return _typed(initial), count, edits, tuple(map(_typed, answers))


def _scan(legs, origin, ready):
    """One chronological pass with an earliest ready time at each stop."""
    labels = [None] * 13
    labels[origin] = ready
    for departure, src, dst, next_ready in legs:
        if labels[src] is not None and labels[src] <= departure:
            if labels[dst] is None or next_ready < labels[dst]:
                labels[dst] = next_ready
    return labels[0]


def _routes(sample, answers, outbound):
    initial, count, _, frames = sample
    trips, searches = timetable(outbound)
    n = len(trips)
    shape = (316, 208, 80) if outbound else (228, 200, 96)
    _require((n, len(searches), len(frames)) == shape, "missing scheduled service or search")
    _require(len(initial) == n + 4 and count == n + len(searches), "timetable dimensions")
    _require(len(answers) == len(frames), "missing frame")
    _require(all(0 <= s <= 12 and 0 <= d <= 12 and s != d for _, s, d, _ in trips),
             "invalid stop")
    expected = (1200, None, 1200) if outbound else (390, 395, 402, 402, 391, 390)
    anchor = n + searches.index((5, 1236 if outbound else 360))
    _require(all(qs and qs[0] == anchor for _, qs in frames[:len(expected)]), "opening search")
    _require(tuple(row[0] for row in answers[:len(expected)]) == expected, "missed transfer")
    inputs = list(initial)
    for t, ((edits, requests), result) in enumerate(zip(frames, answers)):
        for i, value in edits.items():
            inputs[i] = value
        walks = (0, *inputs[n:])
        _require(all(2 <= w <= 6 for w in walks[1:]), "interchange walk outside bounds")
        legs = []
        for i, (departure, src, dst, duration) in enumerate(trips):
            arrival = inputs[i]
            if arrival is None:
                continue
            _require(9 <= duration <= arrival - departure, "invalid running time")
            if outbound:
                # Reverse each live trip in time and space. A deadline becomes
                # a ready time and an earlier answer means a later departure.
                src, dst = dst, src
                departure, arrival = -arrival, -departure
            legs.append((departure, src, dst, arrival + walks[dst]))
        legs.sort()
        _require(len(requests) == len(result), "missing answers")
        for q, answer in zip(requests, result):
            _require(n <= q < count, "expected a passenger search")
            stop, time = searches[q - n]
            best = _scan(legs, stop, -time if outbound else time)
            if outbound and best is not None:
                best = -best
            _require(answer == best, f"route mismatch at frame {t}, request {q}")


def main():
    for seed in (1, 2):
        first, second = cases(seed), cases(seed)
        for batch in (first, second):
            _require(type(batch) is dict and len(batch) == 2
                     and all(type(k) is str and re.fullmatch(r"[a-z]+(?:-[a-z]+)+", k)
                             for k in batch), "expected two lowercase hyphenated names")
        _require(tuple(first) == tuple(second), "case names or order changed")
        _require(set(first) == {"airport-arrivals", "evening-deadlines"}, "case names")
        for name, sample in first.items():
            stats, repeated = {}, {}
            answers = replay(sample, stats=stats)
            _routes(sample, answers, name == "evening-deadlines")
            again = replay(second[name], stats=repeated)
            _require(stats == repeated and
                     _signature(sample, answers) == _signature(second[name], again),
                     f"{name} failed to reproduce for seed {seed}")
            print(name, "seed", seed, stats)


if __name__ == "__main__":
    main()
