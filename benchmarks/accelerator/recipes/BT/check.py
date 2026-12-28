"""Check render tickets by ranking eligible work orders individually."""

import example
from speedups.accelerator import Accelerator


def plain(value):
    if type(value) is tuple:
        for item in value:
            plain(item)
    else:
        assert type(value) is int


def fresh(payload):
    (k, initial, shots, jobs), frames = payload
    windows = list(initial)
    status = [list(row) for row in shots]
    replies = []
    for appointments, changes in frames:
        for seq, minutes in appointments:
            windows[seq] = minutes
        for shot, column, revision in changes:
            status[shot][column] = revision
        ready = []
        for i, (shot, layer, first, stop) in enumerate(jobs):
            seq, cut, layout, motion, lighting = status[shot]
            if min(layout, motion, lighting) < cut and layer == 1:
                continue
            if min(layout, motion) < cut:
                continue
            left = windows[seq]
            priority = 1 + (left <= 90) + (left <= 30)
            ready.append((i, shot, cut, layer, first, stop, priority))
        ready.sort(key=lambda ticket: (-ticket[6], ticket[0]))
        replies.append(tuple(ready[:k]))
    return tuple(replies)


def verify(payload, expected=None):
    plain(payload)
    before = repr(payload)
    assert len(before.encode("ascii")) < 2 * 1024**2
    (k, reviews, shots, jobs), frames = payload
    assert 1 <= k <= len(jobs) and 8 <= len(frames) <= 32
    assert all(0 <= x < (1 << 63) for x in reviews)
    for seq, cut, layout, motion, lighting in shots:
        assert 0 <= seq < len(reviews) and 0 < cut < (1 << 63)
        assert all(0 <= x < (1 << 63) for x in (layout, motion, lighting))
    for shot, layer, first, stop in jobs:
        assert 0 <= shot < len(shots) and layer in (0, 1) and 0 <= first < stop
    for schedule, changes in frames:
        assert len({i for i, _ in schedule}) == len(schedule)
        assert len({(j, f) for j, f, _ in changes}) == len(changes)
        assert all(0 <= i < len(reviews) and 0 <= v < (1 << 63) for i, v in schedule)
        assert all(0 <= j < len(shots) and 1 <= f <= 4 and 0 <= v < (1 << 63)
                   and (f != 1 or v > 0) for j, f, v in changes)
    oracle = fresh(payload)
    if expected is not None:
        assert oracle == expected
    results = [example.direct(payload)]
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        results.append(example.integrated(engine, payload))
    for result in results:
        plain(result)
        assert result == oracle
        assert len(repr(result).encode("ascii")) < 1024**2
    assert before == repr(payload)
    return len(before), len(repr(oracle)), len(set(oracle))


def hand_case():
    setup = (3, (100, 91), ((0, 2, 2, 2, 1), (1, 1, 1, 1, 1)),
             ((1, 1, 0, 12), (0, 0, 0, 12), (0, 1, 0, 12),
              (1, 0, 0, 12), (0, 0, 12, 24)))
    frames = (
        (((0, 90),), ()),
        ((), ((0, 4, 2),)),
        (((1, 30),), ()),
        ((), ((1, 1, 2), (1, 2, 2), (1, 3, 2), (1, 4, 2))),
        ((), ((0, 1, 3), (1, 1, 3))),
        ((), ((1, 2, 3), (1, 3, 3))),
        (((0, 30),), ((0, 2, 3), (0, 3, 3))),
        ((), ((0, 4, 3), (1, 4, 3))),
        ((), ()),
    )
    a = (1, 0, 2, 0, 0, 12, 2)
    b = (4, 0, 2, 0, 12, 24, 2)
    c = (0, 1, 3, 1, 0, 12, 3)
    d = (1, 0, 3, 0, 0, 12, 3)
    e = (2, 0, 3, 1, 0, 12, 3)
    f = (3, 1, 3, 0, 0, 12, 3)
    expected = (
        (a, b, (0, 1, 1, 1, 0, 12, 1)),
        (a, (2, 0, 2, 1, 0, 12, 2), b),
        ((0, 1, 1, 1, 0, 12, 3), (3, 1, 1, 0, 0, 12, 3), a),
        ((0, 1, 2, 1, 0, 12, 3), (3, 1, 2, 0, 0, 12, 3), a),
        (),
        (f,),
        (d, f, (4, 0, 3, 0, 12, 24, 3)),
        (c, d, e),
        (c, d, e),
    )
    verify((setup, frames), expected)


def main():
    title = example.label()
    assert type(title) is str and title.isascii() and 1 <= len(title) <= 70
    assert all(c.isalnum() or c in " -" for c in title)
    hand_case()
    wide = (2, (31,), ((0, 1, 1, 1, 1),) * 129,
            ((128, 1, 0, 12), (0, 0, 0, 12), (128, 0, 0, 12)))
    verify((wide, (((), ()), ((), ((128, 4, 0),))) * 4))
    previous = {}
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed)
        assert streams["local"] != streams["turnover"]
        for kind, payload in streams.items():
            assert previous.get(kind) != payload
            previous[kind] = payload
            size, output, distinct = verify(payload)
            assert distinct > 1
            print(seed, kind, len(payload[0][3]), "jobs", size, "input bytes",
                  output, "reply bytes", distinct, "distinct replies")
    print("All complete render tickets agreed.")


if __name__ == "__main__":
    main()
