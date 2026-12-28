"""Check complete departure slips against hand calculations and fresh scans."""

import re

import example
from speedups.accelerator import Accelerator


def _plain(value):
    if type(value) is tuple:
        for part in value:
            _plain(part)
    else:
        assert type(value) in (bytes, int, str, bool, type(None))


def _reply(result, frames):
    assert type(result) is tuple and len(result) == len(frames)
    assert len(repr(result).encode()) < 1024**2
    for slips, sheets in zip(result, frames):
        assert type(slips) is tuple
        assert len(slips) == sum(s.count(b"STOP ") for s in sheets)
        assert all(type(slip) is bytes for slip in slips)


def _check(payload, expected=None):
    _plain(payload)
    roster, frames = payload
    assert 8 <= len(frames) <= 32
    assert all(len(sheets) == len(roster) for sheets in frames)
    snapshot = repr(payload)
    assert len(snapshot.encode()) < 2 * 1024**2

    reference = example.direct(payload)
    _reply(reference, frames)
    assert repr(payload) == snapshot
    if expected is not None:
        assert reference == expected
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        actual = example.integrated(engine, payload)
        _reply(actual, frames)
        assert actual == reference
        assert repr(payload) == snapshot
    return reference


def _hand():
    roster = ((b"R7", 538), (b"S2", 600))
    tail = (b"STOP 09:06 P3 run=4 dwell=1 Elm\n"
            b"STOP 09:15 P2 run=3 dwell=1 Ridge\n")
    normal = b"STOP 09:00 P1 run=2 dwell=1 Bay\n" + tail
    held = b"STOP 09:00 P1 run=2 dwell=4 Bay\n" + tail
    renamed = b"STOP 09:00 P2 run=2 dwell=4 Bay Dock\n" + tail
    retimed = b"STOP 09:04 P2 run=2 dwell=4 Bay Dock\n" + tail
    short = b"STOP 10:08 P1 run=2 dwell=3 Canal\n"
    long = b"STOP 10:08 P1 run=9 dwell=3 Canal\n"
    frames = ((normal, short), (held, short), (renamed, short), (retimed, long),
              (retimed, long), (normal, long), (held, short), (normal, short))

    # A longer stop at Bay affects Elm, then the printed schedule absorbs it.
    elm = b"R7 | Elm P3 | 09:06 (+0 min)"
    late_elm = b"R7 | Elm P3 | 09:09 (+3 min)"
    ridge = b"R7 | Ridge P2 | 09:15 (+0 min)"
    canal = b"S2 | Canal P1 | 10:08 (+0 min)"
    late_canal = b"S2 | Canal P1 | 10:12 (+4 min)"
    a = (b"R7 | Bay P1 | 09:01 (+1 min)", elm, ridge, canal)
    b = (b"R7 | Bay P1 | 09:04 (+4 min)", late_elm, ridge, canal)
    c = (b"R7 | Bay Dock P2 | 09:04 (+4 min)", late_elm, ridge, canal)
    d = (b"R7 | Bay Dock P2 | 09:04 (+0 min)", late_elm, ridge, late_canal)
    e = (b"R7 | Bay P1 | 09:01 (+1 min)", elm, ridge, late_canal)
    _check((roster, frames), (a, b, c, d, d, e, b, a))


def main():
    assert re.fullmatch(r"[A-Za-z0-9 -]{1,70}", example.label())
    _hand()
    seen = set()
    for seed in (1, 2):
        inputs = example.inputs(seed)
        assert type(inputs) is dict and tuple(inputs) == ("local", "turnover")
        assert inputs == example.inputs(seed)
        for payload in inputs.values():
            assert payload not in seen
            seen.add(payload)
            _, frames = payload
            size = sum(len(sheet) for sheets in frames for sheet in sheets)
            assert 40 * 1024 <= size <= 300 * 1024
            assert len(repr(payload).encode()) < 250 * 1024
            assert len(set(_check(payload))) > 1


if __name__ == "__main__":
    main()
