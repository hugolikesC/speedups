"""Check the league bulletin example without a runner or external data."""

import re

import example
from speedups.accelerator import Accelerator


def immutable(value):
    if type(value) is tuple:
        for item in value:
            immutable(item)
    else:
        assert type(value) in (str, bytes, int, bool, type(None))


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for left, right in zip(actual, expected):
            exact(left, right)
    else:
        assert actual == expected, (actual, expected)


def verify(payload, hand=None):
    immutable(payload)
    saved = repr(payload)
    assert len(saved.encode("utf-8")) < 2 << 20
    setup, frames = payload
    assert 8 <= len(frames) <= 32 and len(setup) == len(dict(setup))
    expected = example.direct(payload)
    immutable(expected)
    assert type(expected) is tuple and len(expected) == len(frames)
    assert len(repr(expected).encode("utf-8")) < 1 << 20
    if hand is not None:
        exact(expected, hand)
    else:
        assert 500 <= sum(len(items) for _, items in frames) <= 5000
        assert len(saved.encode("utf-8")) < 250 * 1024
    for (changes, fixtures), cards in zip(frames, expected):
        assert len(changes) == len(dict(changes))
        assert type(cards) is tuple and len(cards) == len(fixtures)
        for key, card in zip(fixtures, cards):
            code, text, tags = card
            assert type(code) is str and code == key and type(text) is str
            assert type(tags) is tuple
            previous = 0
            for role, (start, end) in tags:
                assert type(role) is str and type(start) is type(end) is int
                assert previous <= start < end <= len(text)
                assert text[start:end] == "@" + role
                previous = end
    assert saved == repr(payload)

    results = []
    for engine in (Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True),
                   Accelerator(), Accelerator(strategy="reuse"),
                   Accelerator(capacity=0, verify=True)):
        results.append(example.integrated(engine, payload))
        assert saved == repr(payload)
    for result in results:
        exact(result, expected)


def hand_check():
    scheduled = (2, "Red", "Blue", "@refs", 485, "A", "Scheduled")
    live = (2, "Red", "Blue", "@refs", 490, "B", "Live")
    draw = (2, "Red", "Blue", "@refs", 490, "B", "Final")
    final = (2, "Red", "Blue", "x@refs @desk2 @scores @refs", 490, "B", "Final")
    setup = (("G", scheduled), ("goals_G", (0, 0)), ("A", ("Bay", "@desk")),
             ("B", ("Gym", "")))
    frames = (
        ((), ("G",)),
        ((("goals_G", (2, 1)),), ("G",)),
        ((("G", live),), ("G", "G")),
        ((("A", ("Bay", "@floor")),), ("G",)),
        ((("G", draw), ("B", ("Gym", "@desk @desk")), ("goals_G", (2, 2))), ("G",)),
        ((("B", ("Gym", "")), ("goals_G", (2, 3)), ("G", final)), ()),
        ((), ("G",)),
        ((), ("G", "G")),
        ((("H", (2, "Gold", "Blue", "", 550, "B", "Scheduled")),), ("H",)),
    )
    a = ("G", "Week 2 | 08:05 | Bay\nScheduled | Red v Blue\n@desk\n@refs",
         (("desk", (44, 49)), ("refs", (50, 55))))
    b = ("G", "Week 2 | 08:10 | Gym\nLive | Red 2-1 Blue\n@refs",
         (("refs", (41, 46)),))
    c = ("G", "Week 2 | 08:10 | Gym\nFinal draw | Red 2-2 Blue\n@desk @desk\n@refs",
         (("desk", (47, 52)), ("desk", (53, 58)), ("refs", (59, 64))))
    d = ("G", "Week 2 | 08:10 | Gym\nFinal - Blue win | Red 2-3 Blue\n"
              "x@refs @desk2 @scores @refs", (("scores", (67, 74)), ("refs", (75, 80))))
    e = ("H", "Week 2 | 09:10 | Gym\nScheduled | Gold v Blue", ())
    verify((setup, frames), ((a,), (a,), (b, b), (b,), (c,), (), (d,), (d, d), (e,)))


def main():
    name = example.label()
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 70
    assert re.fullmatch(r"[a-zA-Z0-9 -]+", name)
    hand_check()
    previous = None
    for seed in (1, 2):
        jobs = example.inputs(seed)
        assert type(jobs) is dict and tuple(jobs) == ("local", "turnover")
        assert jobs == example.inputs(seed)
        assert jobs["local"] != jobs["turnover"]
        for kind, payload in jobs.items():
            if previous is not None:
                assert payload != previous[kind]
            verify(payload)
        assert jobs == example.inputs(seed)
        previous = jobs


if __name__ == "__main__":
    main()
