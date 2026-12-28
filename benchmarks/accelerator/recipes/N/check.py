"""Compare complete workshop boards, including old frames and exact types."""

import example
from speedups.accelerator import Accelerator


def _equal(a, b):
    assert type(a) is type(b)
    if type(a) is tuple:
        assert len(a) == len(b)
        for x, y in zip(a, b):
            _equal(x, y)
    else:
        assert type(a) in (int, str, bytes, bool, type(None))
        assert a == b


def _oracle(payload):
    # Independent line splitting and allocation by total feasible capacity.
    (pages, supplies), frames = payload
    logs = dict(pages)
    fields = dict(supplies)
    result = []
    for edits, changes in frames:
        for name, start, end, inserted in edits:
            data = logs[name]
            assert 0 <= start <= end <= len(data)
            logs[name] = data[:start] + inserted + data[end:]
        fields.update(changes)
        cards = []
        for name, data in logs.items():
            *lines, tail = data.split(b"\n")
            count = sum(line[:4] == b"[ ] " for line in lines)
            draft = tail[:4] == b"[ ] "
            tool, slots = fields[name + "/tool"]
            home, n = fields[name + "/home"]
            extra, m = fields[name + "/extra"]
            used = min(count, len(slots), n + m)
            picks = ((home, min(n, used)), (extra, max(0, used - n)))
            picks = tuple(p for p in picks if p[1])
            plan = (tool, slots[:used]) if used else None
            waiting = max(0, count - len(slots))
            cards.append((name, count, draft, picks, plan, waiting, count - used - waiting))
        result.append(tuple(cards))
    return tuple(result)


def _compare(payload, hand=None):
    before = repr(payload)
    assert len(before.encode()) < 2 * 1024 * 1024
    assert 8 <= len(payload[1]) <= 32
    expected = _oracle(payload)
    if hand is not None:
        _equal(expected, hand)
    assert len(repr(expected).encode()) < 1024 * 1024
    _equal(example.direct(payload), expected)
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", verify=True),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        _equal(example.integrated(engine, payload), expected)
    assert repr(payload) == before


def _hand(padding=b""):
    # A partial marker becomes a draft, then a completed line. Removing
    # the first LF later joins two requests without deleting either marker.
    base = len(padding)
    first = padding + b"[ ] a\n[x] b\nnote [ ] sample\n[ "
    end = len(first)
    stock = (("sheet/home", ("A", 1)), ("sheet/extra", ("B", 2)),
             ("sheet/tool", ("press", (60, 90))))
    frames = (
        ((), ()),
        ((("sheet", end, end, b"] c"),), (("sheet/extra", ("B", 0)),)),
        ((("sheet", end + 3, end + 3, b"\n"),), ()),
        ((("sheet", base + 7, base + 8, b" "),), (("sheet/extra", ("B", 1)),)),
        ((("sheet", base + 5, base + 6, b""),), (("sheet/tool", ("press", ())),)),
        ((), (("sheet/home", ("A", 0)), ("sheet/extra", ("C", 4)))),
        ((), (("sheet/tool", ("press", (90, 120))),)),
        ((("sheet", 0, end + 3, b""),), ()),
        ((("sheet", 0, 0, b"[ "), ("sheet", 2, 2, b"] d\n")), (("sheet/home", ("A", 2)),)),
    )
    payload = (((("sheet", first),), stock), frames)
    a = (("A", 1),)
    rows = (
        ("sheet", 1, False, a, ("press", (60,)), 0, 0),
        ("sheet", 1, True, a, ("press", (60,)), 0, 0),
        ("sheet", 2, False, a, ("press", (60,)), 0, 1),
        ("sheet", 3, False, (("A", 1), ("B", 1)), ("press", (60, 90)), 1, 0),
        ("sheet", 2, False, (), None, 2, 0),
        ("sheet", 2, False, (), None, 2, 0),
        ("sheet", 2, False, (("C", 2),), ("press", (90, 120)), 0, 0),
        ("sheet", 0, False, (), None, 0, 0),
        ("sheet", 1, False, a, ("press", (90,)), 0, 0),
    )
    _compare(payload, tuple((card,) for card in rows))


def check():
    label = example.label()
    assert type(label) is str and 1 <= len(label) <= 70 and label.isascii()
    assert all(c.isalnum() or c in " -" for c in label)
    _hand()
    # Repeat with the second marker spanning a 2 KiB boundary.
    _hand(b"#" * 2040 + b"\n")
    previous = None
    for seed in (1, 2):
        jobs = example.inputs(seed)
        assert type(jobs) is dict and tuple(jobs) == ("local", "turnover")
        _equal(tuple(jobs.items()), tuple(example.inputs(seed).items()))
        assert jobs["local"] != jobs["turnover"]
        for name, payload in jobs.items():
            assert previous is None or previous[name] != payload
            (pages, _), frames = payload
            size = sum(len(page) for _, page in pages)
            size += sum(len(edit[3]) for edits, _ in frames for edit in edits)
            assert 40 * 1024 <= size <= 300 * 1024
            assert len(repr(payload).encode()) < 250 * 1024
            _compare(payload)
        previous = jobs


if __name__ == "__main__":
    check()
