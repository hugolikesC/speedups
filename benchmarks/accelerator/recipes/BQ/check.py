"""Compare all render quotes and queue summaries under the public strategies."""

import re

import example
from speedups.accelerator import Accelerator


def immutable(value):
    if type(value) is tuple:
        for item in value:
            immutable(item)
    else:
        assert type(value) in (int, bool, str, bytes, type(None))


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b)
    else:
        assert actual == expected


def validate(payload):
    immutable(payload)
    assert len(repr(payload).encode("ascii")) < 2 * 1024**2
    initial, frames = payload
    assert type(initial) is tuple and len(initial) >= 2
    assert type(frames) is tuple and 8 <= len(frames) <= 32
    assert all(type(q) is bytes and set(q) <= set(b"ABC.") for q in initial)
    lengths = list(map(len, initial))
    for lane, start, end, patch, jobs in frames:
        assert all(type(i) is int for i in (lane, start, end))
        assert 0 <= lane < len(lengths) and 0 <= start <= end <= lengths[lane]
        assert type(patch) is bytes and set(patch) <= set(b"ABC.")
        lengths[lane] += len(patch) - (end - start)
        assert type(jobs) is tuple
        for job in jobs:
            assert type(job) is tuple and all(type(i) is int for i in job)
            home, partner, plate, count = job
            assert 0 <= home < len(initial) and 0 <= partner < len(initial)
            assert partner != home and 1 <= plate <= 3 and count > 0


def compare(payload, engines, expected=None):
    validate(payload)
    before = repr(payload)
    direct = example.direct(payload)
    immutable(direct)
    assert type(direct) is tuple and len(direct) == len(payload[1])
    assert len(repr(direct).encode("ascii")) < 1024**2
    if expected is not None:
        exact(direct, expected)
    for edit, reply in zip(payload[1], direct):
        changed, resident, work, order = reply
        assert all(type(i) is int for i in (changed, resident, work))
        assert changed == edit[0] and 0 <= resident <= 3 and work >= 0
        jobs = edit[-1]
        assert type(order) is tuple and list(order) == sorted(order)
        assert sorted(row[1] for row in order) == list(range(len(jobs)))
        for quote in order:
            assert type(quote) is tuple and all(type(i) is int for i in quote)
            cost, index, chosen = quote
            assert cost > 0 and chosen in jobs[index][:2]

    saved = []
    for engine in engines:
        actual = example.integrated(engine, payload)
        exact(actual, direct)
        saved.append((actual, direct))
        assert before == repr(payload)
    return saved


def hand(engines, gap):
    # Removing the middle B merges the two A runs across approved frames.
    first = b"A" + b"." * gap + b"BA"
    n = len(first)
    jobs = ((0, 1, 2, 1), (0, 1, 1, 2), (1, 0, 1, 1), (0, 1, 2, 1))
    frames = ((0, n - 2, n - 1, b".", jobs),
              (0, n, n, b"B", jobs),
              (1, 0, 1, b"", jobs),
              (0, n, n + 1, b".", jobs),
              (0, 0, n + 1, b"", ()),
              (1, 0, 0, b"BBB", jobs),
              (0, 0, 0, b"AAA", jobs),
              (0, 1, 2, b"C", jobs))
    expected = (
        (0, 1, 12, ((16, 1, 0), (19, 2, 0), (23, 0, 1), (23, 3, 1))),
        (0, 2, 27, ((25, 2, 1), (30, 0, 0), (30, 3, 0), (39, 1, 0))),
        (1, 0, 0, ((10, 2, 1), (30, 0, 0), (30, 3, 0), (39, 1, 0))),
        (0, 1, 12, ((10, 2, 1), (16, 1, 0), (27, 0, 0), (27, 3, 0))),
        (0, 0, 0, ()),
        (1, 2, 21, ((12, 1, 0), (15, 0, 0), (15, 3, 0), (31, 2, 1))),
        (0, 1, 14, ((18, 1, 0), (21, 2, 0), (29, 0, 0), (29, 3, 0))),
        (0, 1, 40, ((29, 0, 1), (29, 3, 1), (31, 2, 1), (44, 1, 0))),
    )
    return compare(((first, b"B"), frames), engines, expected)


def main():
    name = example.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,70}", name)
    engines = (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
               Accelerator(strategy="reuse", capacity=3, verify=True))
    saved = hand(engines, 1) + hand(engines, 3000)
    previous = None
    for seed in (1, 2):
        cases = example.inputs(seed)
        assert type(cases) is dict and tuple(cases) == ("local", "turnover")
        assert all(type(key) is str for key in cases)
        assert cases == example.inputs(seed) and name == example.label()
        assert cases["local"] != cases["turnover"]
        for kind, payload in cases.items():
            if previous is not None:
                assert payload != previous[kind]
            initial, frames = payload
            size = sum(map(len, initial)) + sum(len(frame[3]) for frame in frames)
            jobs = sum(len(frame[4]) for frame in frames)
            assert 40 * 1024 <= size <= 300 * 1024 and 500 <= jobs <= 5000
            results = compare(payload, engines)
            saved.extend(results)
            rerouted = sum(chosen != frame[4][i][0]
                           for frame, reply in zip(frames, results[0][0])
                           for _, i, chosen in reply[3])
            print(seed, kind, "input bytes", size, "edits", len(frames),
                  "quotes", jobs, "partner quotes", rerouted)
        previous = cases
    for actual, direct in saved:
        exact(actual, direct)
    print("All checks passed")


if __name__ == "__main__":
    main()
