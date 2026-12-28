"""Small standalone checks for the exhibit label queue."""

from textwrap import wrap

import example
from speedups.accelerator import Accelerator


def _plain(value):
    if type(value) is tuple:
        for part in value:
            _plain(part)
    else:
        assert type(value) in (str, int)


def _check(payload, expected):
    before = repr(payload)
    _plain(payload)
    assert len(before.encode()) < 2 * 1024 * 1024
    _plain(expected)
    assert len(repr(expected).encode()) < 1024 * 1024
    reference = example.direct(payload)
    _plain(reference)
    assert reference == expected
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        result = example.integrated(engine, payload)
        _plain(result)
        assert result == expected
    assert repr(payload) == before


def hand():
    small = (5, 1, "ab cd ef")  # "ab cd" fits exactly. One row over.
    wide = (8, 1, "ab cd ef")
    spare = (5, 3, "ab cd")
    two_over = (5, 1, "abc def ghi")
    three_over = (5, 1, "abc def ghi jkl")
    initial = ((0, "East", 10, small), (1, "West", 10, small),
               (2, "East", 11, wide), (3, "West", 12, spare))
    frames = (
        (),
        ((1, "West", 13, small),),
        ((2, "East", 14, two_over), (0, "East", 10, wide)),
        ((3, "West", 15, two_over), (2, "East", 14, two_over)),
        ((1, "West", 16, three_over),),
        ((2, "East", 17, spare), (3, "West", 15, spare), (1, "West", 16, spare)),
        ((0, "East", 10, spare),),
        ((3, "West", 18, wide), (1, "West", 16, small)),
    )
    expected = (
        ((0, "East", 10, 1), (1, "West", 10, 1)),
        ((0, "East", 10, 1), (1, "West", 13, 1)),
        ((2, "East", 14, 2), (1, "West", 13, 1)),
        ((2, "East", 14, 2), (3, "West", 15, 2)),
        ((1, "West", 16, 3), (2, "East", 14, 2)),
        ((0, "East", 10, 0), (1, "West", 16, -2)),
        ((0, "East", 10, -2), (1, "West", 16, -2)),
        ((1, "West", 16, 1), (3, "West", 18, 0)),
    )
    _check(((2, initial), frames), expected)


def independent(payload):
    (k, initial), frames = payload
    assert 8 <= len(frames) <= 32 and 1 <= k <= len(initial)
    assert 500 <= len(initial) + sum(map(len, frames)) <= 5000
    assert tuple(row[0] for row in initial) == tuple(range(len(initial)))
    cards = {}
    replies = []
    for batch in (initial,) + frames:
        assert len({row[0] for row in batch}) == len(batch)
        for slot, gallery, exhibit, (width, height, text) in batch:
            assert 0 <= slot < len(initial) and text.isascii()
            assert all(len(word) <= width for word in text.split())
            extra = len(wrap(text, width=width)) - height
            cards[slot] = slot, gallery, exhibit, extra
        ranked = sorted(cards.values(), key=lambda card: (-card[3], card[0]))
        replies.append(tuple(ranked[:k]))
    return tuple(replies[1:])


def generated():
    title = example.label()
    assert type(title) is str and 1 <= len(title) <= 70
    assert title.isascii() and all(c.isalnum() or c in " -" for c in title)
    prior = None
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed)
        assert streams["local"] != streams["turnover"]
        for name, payload in streams.items():
            if prior is not None:
                assert payload != prior[name]
            _check(payload, independent(payload))
        prior = streams


if __name__ == "__main__":
    hand()
    generated()
