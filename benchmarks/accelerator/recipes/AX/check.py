"""Small public-API checks for the sign planning example."""

import example
from speedups.accelerator import Accelerator


def _immutable(value):
    if type(value) is tuple:
        for part in value:
            _immutable(part)
    else:
        assert type(value) in (str, bytes, int, bool, type(None))


def _reply(value, frames, walks, k):
    assert type(value) is tuple and len(value) == len(frames)
    for row in value:
        assert type(row) is tuple and len(row) == 2
        printing, mount = row
        assert type(printing) is tuple and len(printing) == walks
        assert type(mount) is tuple and len(set(mount)) == len(mount) <= k
        assert all(type(i) is int and i >= 0 for i in printing + mount)
    assert len(repr(value).encode()) < 1024 * 1024


def _compare(payload, hand=None):
    _immutable(payload)
    original = repr(payload)
    assert len(original.encode()) < 2 * 1024 * 1024
    (k, initial, _), frames = payload
    direct = example.direct(payload)
    _reply(direct, frames, len(initial), k)
    if hand is not None:
        assert direct == hand
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        result = example.integrated(engine, payload)
        _reply(result, frames, len(initial), k)
        assert result == direct
    assert repr(payload) == original


def _opening_cutoff(payload):
    (k, initial, exhibits), frames = payload
    assert not frames[0]
    priorities = []
    for walk, (sections, maps, cards) in enumerate(initial):
        bays = [tier for w, tier in exhibits if w == walk]
        priorities.extend(bays[:min(cards, max(0, 4 * sections - maps))])
    priorities.sort(reverse=True)
    assert len(priorities) > k and priorities[k - 1] == priorities[k]


def _hand():
    # IDs 0, 2, 4, 6 occupy the first walk. IDs 1, 3, 5 occupy the second.
    exhibits = ((0, 2), (1, 3), (0, 3), (1, 3), (0, 3), (1, 2), (0, 4))
    setup = (3, ((1, 2, 3), (1, 1, 3)), exhibits)
    frames = (
        ((1, 2, 1),),
        ((1, 2, 2), (0, 1, 1)),
        ((0, 1, 0), (0, 2, 4), (1, 0, 0), (1, 1, 0)),
        ((0, 2, 1),),
        ((0, 0, 0),),
        ((0, 0, 2), (1, 0, 2), (1, 2, 3)),
        ((1, 2, 3),),
        (),
    )
    expected = (
        ((0, 2), (1, 2, 0)),
        ((0, 1), (1, 2, 3)),  # ID 4 loses the four-way tie.
        ((0, 0), (6, 2, 4)),
        ((3, 0), (0,)),
        ((0, 0), ()),
        ((3, 0), (1, 3, 0)),
        ((3, 0), (1, 3, 0)),
        ((3, 0), (1, 3, 0)),
    )
    _compare((setup, frames), expected)


def main():
    name = example.label()
    assert type(name) is str and 1 <= len(name) <= 70 and name.isascii()
    assert all(c.isalnum() or c in " -" for c in name)
    _hand()
    seen = set()
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed)
        for payload in streams.values():
            assert payload not in seen
            seen.add(payload)
            assert 8 <= len(payload[1]) <= 32
            _opening_cutoff(payload)
            _compare(payload)


if __name__ == "__main__":
    main()
