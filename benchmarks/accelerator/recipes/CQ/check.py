"""Check the library queue planner without timing it."""

import example
from speedups.accelerator import Accelerator


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(actual) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same(a, b)
    else:
        assert type(actual) in (str, bytes, int, bool, type(None))
        assert actual == expected, (actual, expected)


def check(payload, expected=None):
    stock, frames = payload
    assert type(stock) is int and stock >= 0
    assert type(frames) is tuple and 8 <= len(frames) <= 32
    assert all(type(q) is bytes and set(q) <= set(b"SHR") for q in frames)
    assert len(repr(payload).encode()) < 2 * 1024 * 1024
    result = example.direct(payload)
    if expected is not None:
        same(result, expected)
    assert type(result) is tuple and len(result) == len(frames)
    assert len(repr(result).encode()) < 1024 * 1024
    for sheets, free, action, amount in result:
        assert all(type(v) is int for v in (sheets, free, amount))
        assert sheets >= 0 and 0 <= free < 8 and amount >= 0
        assert type(action) is str and action in ("refill", "close", "accept")
        if action == "refill":
            assert amount == sheets - stock > 0
        else:
            assert amount == (stock - sheets) * 2 + int(free >= 4)
            assert (action == "close") == (amount == 0)
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        same(example.integrated(engine, payload), result)
    return result


def hand():
    # The same two signs share a sheet until a label splits them up.
    frames = (b"", b"R", b"RR", b"RSR", b"RR", b"SSH", b"SHS", b"SHSR",
              b"SSHR", b"SSHR", b"SSSSSSSH", b"")
    expected = (
        (0, 0, "accept", 2), (1, 4, "accept", 1), (1, 0, "close", 0),
        (2, 4, "refill", 1), (1, 0, "close", 0), (1, 4, "accept", 1),
        (1, 3, "close", 0), (2, 4, "refill", 1), (1, 0, "close", 0),
        (1, 0, "close", 0), (2, 6, "refill", 1), (0, 0, "accept", 2),
    )
    check((1, frames), expected)

    # Append one job after each possible prefix of zero to seven labels.
    probes = tuple(b"S" * i + job for job in (b"S", b"H", b"R") for i in range(8))
    answers = check((2, probes))
    expected_free = (7, 6, 5, 4, 3, 2, 1, 0,
                     6, 4, 4, 2, 2, 0, 0, 6,
                     4, 2, 2, 0, 0, 4, 4, 4)
    assert tuple(a[1] for a in answers) == expected_free
    assert tuple(i for i, a in enumerate(answers) if a[0] == 2) == (15, 21, 22, 23)


def main():
    name = example.label()
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 70
    assert all(c.isalnum() or c in " -" for c in name)
    hand()
    streams = []
    for seed in (1, 2):
        inputs = example.inputs(seed)
        repeat = example.inputs(seed)
        assert type(inputs) is type(repeat) is dict
        assert tuple(inputs) == tuple(repeat) == ("local", "turnover")
        for kind, payload in inputs.items():
            same(payload, repeat[kind])
            assert payload not in streams
            streams.append(payload)
            frames = payload[1]
            byte_count = sum(map(len, frames))
            assert 40 * 1024 <= byte_count <= 300 * 1024
            answers = check(payload)
            print(seed, kind, len(frames), byte_count, len(repr(payload).encode()),
                  len(repr(answers).encode()), len(set(answers)))
    print("PASS hand decisions, all 24 transitions, generation, sizes, exact types and four modes")


if __name__ == "__main__":
    main()
