"""Check complete museum display previews against direct Python."""

import example
from speedups.accelerator import Accelerator


def _immutable(value):
    if type(value) is tuple:
        for element in value:
            _immutable(element)
    else:
        assert type(value) in (bytes, str, int, bool, type(None))


def _compare(payload, expected):
    frozen = repr(payload)
    _, frames = payload
    assert len(repr(expected).encode()) < 1024**2

    def check_reply(result):
        assert type(result) is tuple and len(result) == len(frames)
        for row, (_, requests) in zip(result, frames):
            assert type(row) is tuple and len(row) == len(requests)
            assert all(type(preview) is bytes for preview in row)
        assert result == expected
        assert repr(payload) == frozen

    check_reply(example.direct(payload))
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        check_reply(example.integrated(engine, payload))


def _hand():
    def sheet(short, detail, target, mode=b"detail"):
        return (b"gallery-sheet-v1\n"
                b"exhibit\t0\tCaf\xc3\xa9\t%s\t%s\n"
                b"exhibit\t1\tFair\tPoster\tRed poster\n"
                b"display\t0\t%s\t%s\n"
                b"display\t1\t\tshort\n"
                b"display\t2\t0\tshort\n") % (short, detail, target, mode)

    # Changing the fallback path can leave an identical answer. Subsequent
    # edits must follow the new dependencies even after a silent batch.
    frames = (
        (sheet(b"Ink", b"", b"0"), (1, 0, 2, 0)),
        (sheet(b"Ink", b"Ink", b"0"), (0,)),
        (sheet(b"Blue", b"Ink", b"0"), (2, 0)),
        (sheet(b"Blue", b"", b"0"), (0,)),
        (sheet(b"Blue", b"", b"1"), ()),
        (sheet(b"Blue", b"", b"1"), (0, 1)),
        (sheet(b"Blue", b"", b"1", b"short"), (0,)),
        (sheet(b"Blue", b"", b""), (0, 2)),
    )
    ink = b"Caf\xc3\xa9\nInk"
    blue = b"Caf\xc3\xa9\nBlue"
    expected = ((b"", ink, ink, ink), (ink,), (blue, ink), (blue,), (),
                (b"Fair\nRed poster", b""), (b"Fair\nPoster",), (b"", blue))
    _compare(((2, 3), frames), expected)

    for raw in (b"", b"part", b"\n", frames[0][0]):
        whole = example._scan(raw)
        for cut in range(len(raw) + 1):
            left = example._scan(raw[:cut])
            right = example._scan(raw[cut:])
            assert example._merge(left, right) == whole


def main():
    _hand()
    label = example.label()
    assert type(label) is str and label.isascii() and 1 <= len(label) <= 70
    assert all(ch.isalnum() or ch in " -" for ch in label)
    prior = None
    for seed in (1, 2):
        data = example.inputs(seed)
        assert tuple(data) == ("local", "turnover")
        assert data["local"] != data["turnover"]
        assert data == example.inputs(seed)
        for kind, payload in data.items():
            if prior:
                assert payload != prior[kind]
            _immutable(payload)
            assert len(repr(payload).encode()) < 250 * 1024
            _, frames = payload
            assert 8 <= len(frames) <= 32
            assert 40 * 1024 <= sum(len(raw) for raw, _ in frames) <= 300 * 1024
            assert all(type(raw) is bytes and type(requests) is tuple
                       for raw, requests in frames)
            expected = example.direct(payload)
            assert len(set(expected)) > 1
            _compare(payload, expected)
        prior = data


if __name__ == "__main__":
    main()
