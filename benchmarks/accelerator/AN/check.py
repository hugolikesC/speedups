"""Check source index reservations by direct framing and separate layout rules."""

import re

import workload


def integer(value):
    return type(value) is int and abs(value) < (1 << 63)


def layout(item):
    # Decode fields as bytes and count the independent storage components.
    data = item.to_bytes(8, "little")
    lines = int.from_bytes(data[:2], "little") + 1
    symbols = int.from_bytes(data[2:4], "little")
    end_offset = int.from_bytes(data[4:], "little")
    width = 2 if end_offset <= 65535 else 4
    raw = 32 + 8 * symbols + width * (lines + 1 + 2 * symbols)
    blocks, spare = divmod(raw, 1024)
    return raw, blocks + int(spare != 0)


def direct(payload):
    initial, frames = payload
    assert type(initial) is tuple and not initial
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    total = 0
    out = []
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert type(changes) is tuple and not changes
        assert type(items) is tuple and 8 <= len(items) <= 2048
        total += len(items)
        reply = []
        for item in items:
            assert integer(item) and item >= 0
            score = workload.score(item)
            assert integer(score)
            value = workload.post(score)
            assert integer(value)
            assert (score, value) == layout(item)
            reply.append(value)
        out.append(tuple(reply))
    assert 1024 <= total <= 24000
    return tuple(out)


def exact(result, expected):
    assert type(result) is tuple and len(result) == len(expected)
    for actual, wanted in zip(result, expected):
        assert type(actual) is tuple and all(integer(x) for x in actual)
        assert actual == wanted
    assert len(repr(result).encode("ascii")) <= 1024 * 1024


def verify(payload, saved):
    assert type(payload) is tuple and len(payload) == 2
    before = repr(payload).encode("ascii")
    assert len(before) <= 1024 * 1024
    expected = direct(payload)
    reply = workload.special(payload)
    exact(reply, expected)
    assert repr(payload).encode("ascii") == before
    saved.append((reply, expected))
    return reply


def hand_example(saved):
    # Empty input file, exact block ends, first byte-width change, symbol growth
    # and the maximum descriptor. Each number below is an expected byte count.
    items = (
        0,
        (65535 << 32) | 494,
        (65535 << 32) | 495,
        (65536 << 32) | 494,
        (65536 << 32) | (10 << 16) | 206,
        (65536 << 32) | (10 << 16) | 207,
        (4096 << 32) | (64 << 16) | 110,
        (4096 << 32) | (65 << 16) | 110,
        (1 << 63) - 1,
    )
    sizes = (36, 1024, 1026, 2016, 1024, 1028, 1024, 1036, 1310740)
    blocks = (1, 1, 2, 2, 1, 2, 1, 2, 1281)
    assert tuple(map(workload.score, items)) == sizes
    assert tuple(map(workload.post, sizes)) == blocks
    frames = tuple(((), items * 16) for _ in range(8))
    assert verify(((), frames), saved) == (blocks * 16,) * 8


def regime_changes(saved):
    # Two distinct full batches, short repetitions, longer repetitions, and
    # updates with half their entries inherited from the preceding request.
    def sample(i):
        return ((64000 + i) << 32) | ((i % 400) << 16) | (i % 900)

    first = tuple(sample(i) for i in range(2048))
    second = tuple(sample(i) for i in range(2048, 4096))
    short = first[::256]
    repeated = short * 80
    blocks = (first, second, short, repeated, short[::-1], repeated, repeated,
              first, first[1024:] + second[:1024], second, second[::-1], short)
    verify(((), tuple(((), block) for block in blocks)), saved)


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions for the checks")
    label = workload.label()
    assert type(label) is str and re.fullmatch(r"[a-zA-Z0-9 -]{1,60}", label)
    saved = []
    previous = {}
    for seed in (1, 2):
        streams = workload.cases(seed)
        assert type(streams) is dict and tuple(streams) == ("ordinary", "adverse")
        assert all(type(key) is str for key in streams)
        assert streams == workload.cases(seed)
        assert streams["ordinary"] != streams["adverse"]
        assert workload.label() == label
        for name, payload in streams.items():
            reply = verify(payload, saved)
            _, frames = payload
            items = tuple(i for _, block in frames for i in block)
            assert 3000 <= len(items) <= 8000
            assert any(i < (1 << 48) for i in items) and any(i >= (1 << 48) for i in items)
            assert len(set(items)) < len(items)
            if seed == 2:
                old_payload, old_reply = previous[name]
                assert payload != old_payload and reply != old_reply
            previous[name] = payload, reply
            print(seed, name, "frames", len(frames), "requests", len(items),
                  "unique metadata", len(set(items)),
                  "unique byte counts", len({workload.score(i) for i in items}),
                  "unique block counts", len({x for values in reply for x in values}))
        assert streams == workload.cases(seed)
    hand_example(saved)
    regime_changes(saved)
    for reply, expected in saved:
        exact(reply, expected)
    print("PASS", sum(len(rep) for rep, _ in saved), "complete frames",
          sum(len(row) for rep, _ in saved for row in rep), "ordered answers")


if __name__ == "__main__":
    main()
