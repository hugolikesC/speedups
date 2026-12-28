"""Check both paths with retained replies, mixed line endings and missing copy."""

import re

import example
from speedups.accelerator import Accelerator


def _plain(value):
    if type(value) is tuple:
        for part in value:
            _plain(part)
    else:
        assert type(value) in (int, str, bytes, type(None), bool)


def _shape(payload, reply):
    setup, frames = payload
    assert type(reply) is tuple and len(reply) == len(frames)
    for boards in reply:
        assert type(boards) is tuple and len(boards) == len(setup)
        for result, (name, _, limit, slots) in zip(boards, setup):
            assert type(result) is tuple and len(result) == 3
            board, positions, remaining = result
            assert type(board) is str and board == name
            assert type(positions) is tuple and len(positions) == slots
            assert type(remaining) is int and remaining <= limit
            last = -1
            for index in positions:
                if index is not None:
                    assert type(index) is int and last < index < limit - remaining
                    if last == -1:
                        assert index == 0
                    last = index
            if last == -1:
                assert remaining == limit
    assert len(repr(reply).encode()) < 1 << 20


def _compare(payload, expected=None):
    _plain(payload)
    setup, frames = payload
    assert 8 <= len(frames) <= 32
    for docs in frames:
        assert type(docs) is tuple and len(docs) == sum(board[3] for board in setup)
        assert all(type(doc) is bytes for doc in docs)
    before = repr(payload)
    assert len(before.encode()) < 2 << 20
    baseline = example.direct(payload)
    _shape(payload, baseline)
    if expected is not None:
        assert baseline == expected
    replies = []
    for acc in (Accelerator(), Accelerator(verify=True), Accelerator(strategy='direct'),
                Accelerator(strategy='reuse', capacity=3, verify=True)):
        current = example.integrated(acc, payload)
        _shape(payload, current)
        assert current == baseline
        replies.append(current)
    assert all(saved == baseline for saved in replies)
    assert repr(payload) == before
    return baseline


def _manual():
    setup = (('East', 8, 55, 3), ('West', 6, 26, 2))
    a = b'Label title: Rail map\nLabel text: Red ink on paper'
    revision = b'Format: map\nLabel title: Rail map\nLabel text: Tan ink on paper\n'
    b = b'Label title: Ticket stub\r\nLabel text: Blue\r\nMount: mat\r\n'
    c = b'Label title: Stamp\nLabel text: A seal'
    d = b'Label title: Rail\nLabel text: Red ink'
    u = b'Label title: Pending\nMount: mat'
    frames = ((a, u, b, c, d), (b, a, u, d, b''), (a, a, c, u, c),
              (revision, a, c, u, c), (u, u, b'', u, b''), (b, b, b, b, b),
              (c, d, u, d, c), (a, u, b, c, d))
    # East label heights are A=23, B=25, C=18, D=18. D wraps to 23 in West.
    expected = (
        (('East', (0, None, 23), 7), ('West', (0, 18), -15)),
        (('East', (0, 25, None), 7), ('West', (0, None), 3)),
        (('East', (0, 23, 46), -9), ('West', (None, 0), 8)),
        (('East', (0, 23, 46), -9), ('West', (None, 0), 8)),
        (('East', (None, None, None), 55), ('West', (None, None), 26)),
        (('East', (0, 25, 50), -20), ('West', (0, 25), -24)),
        (('East', (0, 18, None), 19), ('West', (0, 23), -15)),
        (('East', (0, None, 23), 7), ('West', (0, 18), -15)),
    )
    _compare((setup, frames), expected)


def main():
    name = example.label()
    assert type(name) is str and re.fullmatch('[A-Za-z0-9 -]{1,70}', name)
    _manual()
    previous = {}
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ('local', 'turnover')
        assert streams == example.inputs(seed)
        assert streams['local'] != streams['turnover']
        for mode, payload in streams.items():
            answer = _compare(payload)
            frames = payload[1]
            assert len(set(frames)) > 1 and len(set(answer)) > 1
            if seed == 2:
                assert frames != previous[mode]
            previous[mode] = frames
            size = sum(len(doc) for frame in frames for doc in frame)
            assert 40 * 1024 <= size <= 300 * 1024
            print(seed, mode, len(frames), 'frames,', sum(map(len, frames)), 'records,',
                  size, 'bytes, repr sizes', len(repr(payload)), len(repr(answer)))
    print('Hand case and all four accelerator configurations passed.')


if __name__ == '__main__':
    main()
