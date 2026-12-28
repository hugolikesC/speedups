"""Verify the two preflight paths and the splice between each pair of exports."""

import example
from speedups.accelerator import Accelerator


def engines():
    return (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
            Accelerator(strategy="reuse", capacity=3, verify=True))


def verify_reply(reply, length):
    assert type(reply) is tuple and len(reply) == length
    for item in reply:
        assert type(item) is tuple and len(item) == 2
        decision, seconds = item
        assert type(decision) is str
        assert decision in ("empty", "finish label", "ready", "split")
        if decision == "finish label":
            assert seconds is None
        else:
            assert type(seconds) is int and seconds >= 0
    assert len(repr(reply).encode("ascii")) < 1024 * 1024


def verify_splices(engine, frames):
    for old, new in zip(frames, frames[1:]):
        a, b, p, q = engine.bounds(old, new)
        assert 0 <= a <= b <= len(old) and 0 <= p <= q <= len(new)
        assert old[:a] == new[:p] and old[b:] == new[q:]
        assert old[:a] + new[p:q] + old[b:] == new
        if a < len(old) and p < len(new):
            assert old[a] != new[p]
        if b > a and q > p:
            assert old[b - 1] != new[q - 1]


def exercise(payload, expected=None):
    assert type(payload) is tuple and len(payload) == 2
    limit, frames = payload
    assert type(limit) is int and limit >= 0
    assert type(frames) is tuple and 8 <= len(frames) <= 32
    assert all(type(doc) is bytes for doc in frames)
    assert len(repr(payload).encode("ascii")) < 2 * 1024 * 1024
    verify_splices(Accelerator(), frames)
    baseline = example.direct(payload)
    verify_reply(baseline, len(frames))
    if expected is not None:
        assert baseline == expected
    for engine in engines():
        result = example.integrated(engine, payload)
        verify_reply(result, len(frames))
        assert result == baseline, (result, baseline)
    return baseline


def hand_check():
    first = b'G1,E1,Jar,"Red"'
    pair = first + b'\nG1,E2,Bowl,"Blue"'
    draft = first[:-1] + b'\nG1,E2,Bowl,"Blue"'
    merged = first[:-1] + b'\nG1,E2,Bowl,Blue"'
    exact = first + b'\nG1,E2,Bowl,"Blue\nGrey"'
    longer = exact[:-1] + b'\nGreen"'
    escaped = b'G1,E1,Jar,"The ""red"" rim"\r\n\r\nG1,E2,Bowl,"Blue"\r\n'
    frames = (b"", first, pair, draft, merged, exact, longer, escaped,
              escaped, b"\r\n\n", b'G1,E1,Jar,"\n\n"', b"")
    expected = (("empty", 0), ("ready", 12), ("ready", 24), ("finish label", None),
                ("ready", 16), ("ready", 28), ("split", 32), ("ready", 24),
                ("ready", 24), ("empty", 0), ("ready", 20), ("empty", 0))
    exercise((28, frames), expected)


def main():
    title = example.label()
    assert type(title) is str and title.isascii() and 1 <= len(title) <= 70
    assert all(c.isalnum() or c in " -" for c in title)
    hand_check()
    previous = {}
    for seed in (1, 2):
        jobs = example.inputs(seed)
        assert type(jobs) is dict and tuple(jobs) == ("local", "turnover")
        assert jobs == example.inputs(seed)
        for name, payload in jobs.items():
            if name in previous:
                assert payload != previous[name]
            previous[name] = payload
            replies = exercise(payload)
            size = sum(map(len, payload[1]))
            assert 40 * 1024 <= size <= 300 * 1024
            assert len(set(replies)) > 1
            if name == "local":
                assert ("finish label", None) in replies
            print(seed, name, len(replies), "frames,", size, "snapshot bytes,",
                  len(repr(payload).encode("ascii")), "repr bytes")
    print("hand example and four engine configurations passed")


if __name__ == "__main__":
    main()
