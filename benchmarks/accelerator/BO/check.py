"""Check complete photo-key frames against scalar replay and a field decoder."""

import re

import workload


def _integer(x):
    return type(x) is int and abs(x) < 2**63


def _model(word):
    review, flags = divmod(word % 65536, 256)
    subject = flags % 8
    light = (flags // 8) % 4
    excluded = flags >= 32
    status, clarity = divmod(review, 64)
    if not subject or not light or excluded or status == 3:
        return -1, 0
    points = clarity + (0, 20, 40)[status]
    band = sum(points >= cutoff for cutoff in range(0, 100, 10))
    return points, band


def _direct(payload):
    initial, frames = payload
    assert initial == ()
    expected = []
    for changes, items in frames:
        assert changes == ()
        answer = []
        for item in items:
            raw = workload.score(item)
            key = workload.post(raw)
            assert _integer(raw) and _integer(key)
            assert (raw, key) == _model(item)
            answer.append(key)
        expected.append(tuple(answer))
    return tuple(expected)


def _check(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and not initial
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert type(changes) is tuple and not changes
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert all(map(_integer, items))
        total += len(items)
    assert 1024 <= total <= 24000
    assert len(repr(payload).encode("ascii")) <= 1 << 20

    expected = _direct(payload)
    result = workload.special(payload)
    assert type(result) is tuple and len(result) == len(frames)
    for reply, (_, items) in zip(result, frames):
        assert type(reply) is tuple and len(reply) == len(items)
        assert all(map(_integer, reply))
    assert len(repr(result).encode("ascii")) <= 1 << 20
    assert result == expected
    return result


def _pack(pages):
    return (), tuple(((), page) for page in pages)


def _edges():
    # Two photos share a band. The last three fail for different reasons.
    sample = (0x0009, 0x0909, 0x0A12, 0x4F0C, 0xB214, 0xBF14, 0xC009, 0x3F49, 0x3F01)
    assert tuple(map(workload.score, sample)) == (0, 9, 10, 35, 90, 103, -1, -1, -1)
    expected = (1, 1, 2, 4, 10, 10, 0, 0, 0)
    assert _check(_pack((sample * 16,) * 8)) == (expected * 16,) * 8

    # Test every possible 16-bit record within the per-batch bounds.
    for base in range(0, 65536, 16384):
        _check(_pack(tuple(range(i, i + 2048)) for i in range(base, base + 16384, 2048)))

    # Preserve ends across insertion, deletion and changes straddling block edges.
    base = tuple((i << 8) | 9 for i in range(160))
    extra = (-1, 2**63 - 1, 1 - 2**63, 65536 + 9, -65536 + 9)
    pages = [base, base[:32] + extra + base[32:], base, base[32:], base[:64], base]
    for i in (0, 31, 32, 63, 64, 127, 159):
        pages.extend((base[:i] + (0,) + base[i + 1:], base))
    pages.extend((extra + base, base + extra, base[::-1]))
    _check(_pack(pages))


def main():
    label = workload.label()
    assert type(label) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", label)
    saved = {}
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert all(type(name) is str for name in cases)
        for name, payload in cases.items():
            result = _check(payload)
            saved[seed, name] = payload, result
            pages = [items for _, items in payload[1]]
            total = sum(map(len, pages))
            assert 3000 <= total <= 8000
            assert all(0 <= x < 65536 for page in pages for x in page)
            changes = [len(b) - sum(x == y for x, y in zip(a, b))
                       for a, b in zip(pages, pages[1:])]
            if name == "ordinary":
                assert max(changes) <= 12
            assert sum(changes) > 0 and len(set(result)) > 1
            print(seed, name, "frames", len(pages), "items", total,
                  "new or changed entries", sum(changes), "of", total - len(pages[0]),
                  "visible keys", sum(v > 0 for row in result for v in row))
    _edges()
    for name in ("ordinary", "adverse"):
        assert saved[1, name][0] != saved[2, name][0]
        assert saved[1, name][1] != saved[2, name][1]
    for seed in (2, 1):
        replay = workload.cases(seed)
        for name in ("adverse", "ordinary"):
            payload, answer = saved[seed, name]
            assert replay[name] == payload and workload.label() == label
            assert answer == _direct(payload) == workload.special(replay[name])
    print("All checks passed.")


if __name__ == "__main__":
    main()
