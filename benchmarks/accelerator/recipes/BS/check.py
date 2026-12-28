"""Verify the studio dispatch example against fixed decisions and fresh sorting."""

import re

import example
from speedups.accelerator import Accelerator


def _hand():
    layers = ((140, 12), (140, 12), (153, 11), (0, 5))
    scenes = ((0, None), (3, None))
    shots = ((0, 60, 2, 1), (1, 120, 10, 1), (1, 120, 13, 1),
             (1, 120, 15, 1), (1, 120, 18, 1))
    queue = (0, 1, 2, 3, 4)
    frames = (
        ((), (), (), queue),
        ((), ((0, (1, None)),), (), queue),
        (((0, (0, 12)),), (), (), (2, 0, 1, 3, 4)),
        (((1, (0, 12)),), (), (), queue),
        ((), ((0, (1, 2)),), (), (4, 3, 0, 2)),
        ((), (), (), (4, 0, 3)),
        (((2, (140, 12)),), (), ((4, (1, 120, 10, 1)),), (4, 0, 3)),
        ((), ((0, (1, None)),), (), (4, 0, 3)),
    )
    # The first delivery numbers are 6, 5, 6, 7, 8. Shot 0 first switches
    # to an equally slow layer. Its overlay later misses by three seconds.
    expected = ((0, 2), (0, 2), (2, 0), (2, 1), (2, 3), (0, 3), (0, 4), (4, 0))
    return ((2, layers, scenes, shots), frames), expected


def _plain(value):
    if type(value) is tuple:
        for child in value:
            _plain(child)
    else:
        assert value is None or type(value) is int


def _reply(reply, lanes, frames):
    assert type(reply) is tuple and len(reply) == len(frames)
    assert len(repr(reply).encode()) < 1024 * 1024
    for selected, frame in zip(reply, frames):
        assert type(selected) is tuple and len(selected) == lanes
        assert all(type(i) is int and i in frame[3] for i in selected)
        assert len(set(selected)) == lanes


def _compare(payload, expected=None):
    _plain(payload)
    snapshot = repr(payload)
    assert len(snapshot.encode()) < 2 * 1024 * 1024
    (lanes, layers, scenes, shots), frames = payload
    assert 8 <= len(frames) <= 32
    for layer_edits, scene_edits, shot_edits, queue in frames:
        for changes, records in ((layer_edits, layers), (scene_edits, scenes), (shot_edits, shots)):
            assert len(dict(changes)) == len(changes)
            assert all(0 <= i < len(records) and len(row) == len(records[i]) for i, row in changes)
        assert 0 < lanes <= len(queue) == len(set(queue))
        assert all(0 <= i < len(shots) for i in queue)
    reference = example.direct(payload)
    _reply(reference, lanes, frames)
    if expected is not None:
        assert reference == expected
    assert repr(payload) == snapshot
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        answer = example.integrated(engine, payload)
        _reply(answer, lanes, frames)
        assert answer == reference
        assert repr(payload) == snapshot
    assert reference == example.direct(payload)
    return reference


def main():
    name = example.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,70}", name)
    assert name.strip() and example.label() == name
    _compare(*_hand())
    prior = None
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert all(type(key) is str for key in streams)
        assert streams == example.inputs(seed)
        assert streams["local"] != streams["turnover"]
        for mode, payload in streams.items():
            if prior is not None:
                assert payload[0] != prior[mode][0] and payload[1] != prior[mode][1]
            count = sum(len(frame[3]) for frame in payload[1])
            assert 500 <= count <= 5000
            result = _compare(payload)
            assert len(set(result)) > 1
            print(seed, mode, "shots", count, "payload bytes", len(repr(payload).encode()),
                  "reply bytes", len(repr(result).encode()), "distinct orders", len(set(result)))
        assert streams == example.inputs(seed)
        prior = streams
    print("PASS hand case and all full replies in four configurations")


if __name__ == "__main__":
    main()
