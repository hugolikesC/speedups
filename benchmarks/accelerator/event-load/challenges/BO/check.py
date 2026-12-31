"""Check the handoff cases by testing coverage of each constant interval."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def by_coverage(horizon, events):
    # No event can start or stop inside an interval between two cuts.
    # Recompute the entire load from the original triples for each interval.
    cuts = {0, horizon}
    for a, b, _ in events:
        cuts.update((a, b))
    times = sorted(cuts)
    histogram = {}
    for left, right in zip(times, times[1:]):
        occupied = sum(w for a, b, w in events if a <= left and right <= b)
        histogram[occupied] = histogram.get(occupied, 0) + right - left
    return tuple(sorted(histogram.items()))


def tick_control(horizon, events):
    assert 0 <= horizon <= 160
    bins = {}
    for t in range(horizon):
        level = sum(w for a, b, w in events if a <= t < b)
        bins[level] = bins.get(level, 0) + 1
    return tuple(sorted(bins.items()))


def hand_examples(answers):
    # In relay, four teams hold seven units for 3, 1, 5 and 3 ticks
    # consecutively. No empty instant lies between adjacent shifts.
    assert answers["relay"] == ((7, 3 + 1 + 5 + 3),)

    # Vacancy is idle on [0,1) and [7,8). Only [11,12) has both
    # teams, so 2 and 5 appear alone for 3+3 and 3+4 ticks.
    # The outgoing team releases three units on the final two ticks.
    assert answers["vacancy"] == ((-3, 2), (0, 2), (2, 3 + 3), (5, 3 + 4), (7, 1))

    # Six units remain through both handoffs. The releases of four,
    # nine and six occupy three, five and three ticks respectively.
    assert answers["relief"] == ((6 - 9, 5), (6 - 6, 3), (6 - 4, 3), (6, 2 + 2))


def main():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    assert examples == cases()
    answers = {}
    large_horizons = 0
    max_count = 0
    for example in examples:
        assert type(example) is tuple and len(example) == 4
        label, horizon, events, answer = example
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in answers
        assert type(horizon) is int and 0 <= horizon <= 10**15
        assert type(events) is tuple and len(events) <= 200_000
        for row in events:
            assert type(row) is tuple and len(row) == 3
            a, b, w = row
            assert type(a) is type(b) is type(w) is int
            assert 0 <= a <= b <= horizon and -1_000_000 <= w <= 1_000_000

        assert type(answer) is tuple
        previous = None
        for pair in answer:
            assert type(pair) is tuple and len(pair) == 2
            load, duration = pair
            assert type(load) is type(duration) is int and duration > 0
            assert previous is None or previous < load
            previous = load
        assert sum(d for _, d in answer) == horizon, label
        area = sum((b - a) * w for a, b, w in events)
        assert sum(load * d for load, d in answer) == area, label
        assert answer == by_coverage(horizon, events), label
        if horizon <= 160:
            assert answer == tick_control(horizon, events), label
        if label == "fleet":
            assert area < -(1 << 63)
            assert answer[0][0] < -(1 << 31) and answer[1][0] > (1 << 31) - 1

        large_horizons += horizon == 10**15
        max_count = max(max_count, len(events))
        answers[label] = answer

    assert large_horizons >= 2 and max_count >= 80
    hand_examples(answers)
    print("All eight occupancy cases passed coverage, duration and signed integral checks")


if __name__ == "__main__":
    main()
