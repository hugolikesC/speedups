"""Short exhaustive streams, nested reads, recovery and budget checks."""

from itertools import product

from experiment import Reuse, compare, examples


def lookup(view, key):
    if view[0]:
        return None
    return key, view[view[1]]


def effort(key, answer):
    return 1 if answer is None else 3


def switches():
    # A trial with room for one read enters a longer branch. The inner
    # lookup overflows, so the outer lookup must already be uninstrumented.
    args = ([1, 2, 0], lookup, effort)
    growth = [(0,)] * 3 + [(0, 0), (0,), (2, 1), (0,)]
    row = compare(*args, growth, cap=3, rate=1, floor=1)
    assert row[5:8] == (1, 1, 1)
    choices = ((0,), (1,), (0, 0), (0, 1), (1, 1), (2, 1))
    prefix = [(0,)] * 5
    for suffix in product(choices, repeat=4):
        for buckets in (1, 3):
            compare(*args, prefix + list(suffix), cap=6, rate=1,
                    floor=1, buckets=buckets)


def phases():
    for name, args, events, options in examples():
        row = compare(*args, events, **options)
        if name in ("billing", "booking", "drawing"):
            fast = Reuse(*args, **options)
            plain = list(args[0])
            saved, counts = [], []
            for start in (0, 80, 160):
                hits = fast.hits
                for event in events[start:start + 80]:
                    if len(event) == 2:
                        i, value = event
                        plain[i] = value
                        fast.write(i, value)
                    else:
                        want = args[1](plain, *event)
                        got = fast.ask(*event)
                        assert got == want
                        saved.append((got, want))
                counts.append(fast.hits - hits)
            assert counts[0] and not counts[1] and counts[2]
            print(name, "hits per 40 queries", *counts)
            del fast
            assert all(got == want for got, want in saved)
        else:
            assert row[4] == 0 and row[2] == row[3]
            if name in ("new-key", "too-long", "cheap"):
                assert row[5] == row[-1] == 0
            if name == "storm":
                assert row[8:11] == (31, 0, 1)
            if name == "growth":
                assert row[5:8] == (1, 8, 1)


if __name__ == "__main__":
    switches()
    phases()
    print("Checks passed.")
