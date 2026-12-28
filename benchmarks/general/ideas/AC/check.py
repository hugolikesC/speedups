"""Small adversarial checks for the packed-range demonstration."""

from random import Random

from experiment import Direct, FullKeys, Tickets, contrast, layout, stock


def signed(data, start, stop):
    return sum(data[i] - 128 for i in range(start, stop))


def exercise(kernel, stream):
    direct, full, tickets = Direct(kernel), FullKeys(kernel), Tickets(kernel)
    saved = []
    for data, requests in stream:
        expected = direct.run(data, requests)
        for trial in (full, tickets):
            answer = trial.run(data, requests)
            assert answer == expected
            assert all(type(v) is int for _, v in answer)
            saved.append((answer, expected))
            c = trial.counts
            assert c.calls + c.hits == direct.counts.calls
            assert c.inserts - c.evictions - c.clashes == len(trial.cache)
        assert len(full.cache) <= 24 and len(tickets.cache) <= 16
        assert full.counts.live == sum(map(len, full.cache)) <= 24 * 256
        assert tickets.counts.live == sum(len(k) for k, _ in tickets.cache.values()) <= 4096
    del trial, full, tickets
    assert all(answer == want for answer, want in saved)


def batches():
    rng = Random(2)
    yield b"", []
    yield b"", [(0, 0, 0)]
    for n in (0, 1, 31, 32, 33, 63, 64, 127, 128, 253, 254, 255, 256, 257, 1024):
        raw = rng.randbytes(n)
        for pad in (9, 1, 4, 0):
            # Same range contents at a different position, repeated IDs,
            # overlapping requests and a change outside the sampled bytes.
            buf = bytes([pad]) * pad + raw + b"\xff"
            end = pad + n
            yield buf, [(2, pad, end), (2, pad, end), (-1, 0, end),
                        (pad, pad + 1, end + 1), (2, pad, end)]
    pool = [rng.randbytes(32 + i * 5) for i in range(40)]
    for i in range(100):
        raw = pool[i % 40]
        yield raw, [(i, 0, len(raw))] * 3


def policy_checks():
    cache = Tickets(signed)
    first = b"\x80" * 128 + b"!"
    assert [cache.one(first, 0, 128) for _ in range(3)] == [0, 0, 0]
    assert cache.counts.hits == 1 and cache.counts.copied == 128
    second = first[:127] + b"\x7f!"
    assert cache.one(second, 0, 128) == -1 and cache.counts.clashes == 1
    for _ in range(8):
        assert cache.one(second, 0, 128) == -1
    assert cache.counts.copied == 128
    for _ in range(3):
        assert cache.one(second, 0, 128) == -1
    assert cache.counts.hits == 2 and cache.counts.copied == 256

    cache = Tickets(signed)
    for i in range(128):
        assert cache.one(bytes([i]) * 32, 0, 32) == 32 * (i - 128)
    for _ in range(384):
        assert cache.one(first, 0, 128) == 0
    assert cache.counts.probes == 128 and cache.counts.hits == 0
    for _ in range(3):
        assert cache.one(first, 0, 128) == 0
    assert cache.counts.probes == 131 and cache.counts.hits == 1


if __name__ == "__main__":
    for fn in (signed, layout, contrast, stock):
        exercise(fn, batches())
    policy_checks()
    print("ok")
