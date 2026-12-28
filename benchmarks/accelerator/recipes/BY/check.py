"""Check complete queues and character highlights in all supported modes."""

import example
from speedups.accelerator import Accelerator


def hand_case():
    initial = (('edit', 'A'), ('locked', 'B'),
               ('A', (1, 6, 'P', 'HOLD[FX-007]')), ('B', (3, 3, 'R', 'OK')),
               ('P', (2, 'HOLD[BG-003]')), ('R', (1, 'clear')))
    proxy, full = ('edit', 'proxy'), ('locked', 'full')
    frames = (
        ((), (proxy, full, proxy)),
        ((('edit', 'B'),), (proxy, full)),
        ((('P', (3, 'clear')),), (proxy,)),
        ((('edit', 'A'),), (proxy,)),
        ((('A', (1, 6, 'P', 'ONHOLD[FX-007]')),), (proxy,)),
        ((('P', (4, 'HOLD[INK-012]')),), ()),
        ((), (proxy,)),
        ((('edit', 'C'), ('C', (0, 0, 'R', ''))), (proxy,)),
    )
    a = 'A proxy 1-5/4 (2f) P.v2\nHOLD[FX-007]\nHOLD[BG-003]'
    b = 'B full 0-7/1 (8f) R.v1\nOK\nclear'
    c = 'B proxy 3-3/4 (1f) R.v1\nOK\nclear'
    d = 'A proxy 1-5/4 (2f) P.v3\nHOLD[FX-007]\nclear'
    e = 'A proxy 1-5/4 (2f) P.v3\nONHOLD[FX-007]\nclear'
    f = 'A proxy 1-5/4 (2f) P.v4\nONHOLD[FX-007]\nHOLD[INK-012]'
    g = 'C proxy 0-0/4 (1f) R.v1\n\nclear'
    both = (('FX-007', 24, 36), ('BG-003', 37, 49))
    expected = (
        (((1, b, ()),), ((0, a, both), (2, a, both))),
        (((0, c, ()), (1, b, ())), ()),
        (((0, c, ()),), ()),
        ((), ((0, d, (('FX-007', 24, 36),)),)),
        (((0, e, ()),), ()),
        ((), ()),
        ((), ((0, f, (('INK-012', 39, 52),)),)),
        (((0, g, ()),), ()),
    )
    return (initial, frames), expected


def immutable(value):
    if type(value) is tuple:
        for item in value:
            immutable(item)
    else:
        assert type(value) in (str, bytes, int, bool, type(None))


def verify_reply(reply, frames):
    immutable(reply)
    assert type(reply) is tuple and len(reply) == len(frames)
    assert len(repr(reply).encode('utf-8')) < 1 << 20
    for (ready, waiting), (_, requests) in zip(reply, frames):
        positions = []
        for held, group in enumerate((ready, waiting)):
            assert type(group) is tuple
            previous = -1
            for pos, text, marks in group:
                assert type(pos) is int and pos > previous
                previous = pos
                positions.append(pos)
                assert type(text) is str and type(marks) is tuple and bool(marks) == bool(held)
                end = 0
                for ticket, start, stop in marks:
                    assert type(ticket) is str and type(start) is type(stop) is int
                    assert end <= start < stop <= len(text)
                    assert text[start:stop] == 'HOLD[' + ticket + ']'
                    end = stop
        assert sorted(positions) == list(range(len(requests)))


def check(payload, expected=None):
    immutable(payload)
    initial, frames = payload
    assert type(initial) is tuple and type(frames) is tuple and 8 <= len(frames) <= 32
    before = repr(payload)
    assert len(before.encode('utf-8')) < 2 << 20
    direct = example.direct(payload)
    verify_reply(direct, frames)
    if expected is not None:
        assert direct == expected
    else:
        assert 500 <= sum(len(requests) for _, requests in frames) <= 5000
        assert any(ready for ready, _ in direct) and any(waiting for _, waiting in direct)
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy='direct'),
                   Accelerator(strategy='reuse', capacity=3, verify=True)):
        actual = example.integrated(engine, payload)
        verify_reply(actual, frames)
        assert actual == direct
    assert before == repr(payload)
    return direct


def main():
    tag = example.label()
    assert type(tag) is str and 1 <= len(tag) <= 70 and tag.isascii()
    assert all(c.isalnum() or c in ' -' for c in tag)
    check(*hand_case())
    past = {}
    for seed in (1, 2):
        jobs = example.inputs(seed)
        assert type(jobs) is dict and tuple(jobs) == ('local', 'turnover')
        assert jobs == example.inputs(seed) and jobs['local'] != jobs['turnover']
        for name, payload in jobs.items():
            reply = check(payload)
            if name in past:
                old, answers = past[name]
                assert old != payload and answers != reply
            past[name] = payload, reply
        assert jobs == example.inputs(seed) and example.label() == tag


if __name__ == '__main__':
    main()
