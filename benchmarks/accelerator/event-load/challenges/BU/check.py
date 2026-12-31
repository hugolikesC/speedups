"""Verify the analytical profiles independently on intervals and tiny ticks."""

from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def recount(horizon, events):
    # Test membership afresh on each distinct span, with no running load.
    cuts = {0, horizon}
    for start, stop, _ in events:
        cuts.add(start)
        cuts.add(stop)
    ordered = sorted(cuts)
    durations = {}
    for left, right in zip(ordered, ordered[1:]):
        level = sum(w for a, b, w in events if a <= left and right <= b)
        durations[level] = durations.get(level, 0) + right - left
    return tuple(sorted(durations.items()))


def hand_checks(traces):
    # The initial nine drops to six at tick one. Both replacements keep
    # that six until tick twelve, leaving one final idle tick.
    assert traces["handoff"] == (9, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 0)
    # Minus nine plus four becomes a single minus five. The extra three
    # covers four middle ticks, two before and two after the exchange.
    assert traces["debt"] == (0, 0, -5, -5, -2, -2, -2, -2, -5, -5, 0, 0)


def main():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8 and cases() == batch
    labels = set()
    traces = {}
    large = longest = 0
    for case in batch:
        assert type(case) is tuple and len(case) == 4
        label, horizon, events, answer = case
        assert type(label) is str and label not in labels
        assert label.isascii() and label.isalpha() and label.islower()
        labels.add(label)
        assert type(horizon) is int and 0 <= horizon <= 10**15
        large += horizon == 10**15
        assert type(events) is tuple and len(events) <= 200_000
        longest = max(longest, len(events))

        starts, ends = {}, {}
        for event in events:
            assert type(event) is tuple and len(event) == 3
            a, b, w = event
            assert type(a) is type(b) is type(w) is int
            assert 0 <= a <= b <= horizon and abs(w) <= 1_000_000
            if a < b and w:
                starts[a] = starts.get(a, 0) + w
                ends[b] = ends.get(b, 0) + w
        if horizon:
            assert any(starts[t] == ends[t] != 0 for t in starts.keys() & ends.keys())

        assert type(answer) is tuple
        previous = None
        for pair in answer:
            assert type(pair) is tuple and len(pair) == 2
            level, duration = pair
            assert type(level) is type(duration) is int and duration > 0
            assert previous is None or previous < level
            previous = level
        assert sum(d for _, d in answer) == horizon
        assert sum(k * d for k, d in answer) == sum((b - a) * w for a, b, w in events)
        assert recount(horizon, events) == answer, label

        if horizon <= 256:
            trace = tuple(sum(w for a, b, w in events if a <= t < b)
                          for t in range(horizon))
            assert tuple(sorted(Counter(trace).items())) == answer
            traces[label] = trace

    hand_checks(traces)
    assert large >= 2 and longest >= 80
    print("Verified eight profiles, two hand traces and all signed integrals")


if __name__ == "__main__":
    main()
