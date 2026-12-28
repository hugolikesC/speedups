"""Check complete preview decisions using an independent byte-by-byte model."""

from speedups.accelerator import Accelerator

import example


def _reference(payload):
    sizes, frames = payload
    answers = []
    for queue, candidate, bundle, quota in frames:
        used = slot = 0
        for byte in queue:
            atlas, size = divmod(byte, 16)
            used += size + 1
            if atlas and atlas != slot:
                used += sizes[atlas]
                slot = atlas
        extra = 1 + (bundle - 1) // 65536
        if candidate != slot:
            extra += sizes[candidate]
        left = quota - used
        action = "append" if extra <= left else "defer" if left >= 0 else "split"
        answers.append((used, slot, extra, action))
    return tuple(answers)


def _check_payload(payload):
    assert type(payload) is tuple and len(payload) == 2
    assert len(repr(payload).encode("ascii")) < 2 * 1024 * 1024
    sizes, frames = payload
    assert type(sizes) is tuple and len(sizes) == 16 and sizes[0] == 0
    assert all(type(x) is int and x >= 0 for x in sizes)
    assert type(frames) is tuple and 8 <= len(frames) <= 32
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 4
        queue, slot, bundle, quota = frame
        assert type(quota) is int and quota >= 0
        assert type(queue) is bytes
        assert type(slot) is int and 1 <= slot <= 15
        assert type(bundle) is int and bundle > 0
        total += len(queue)
    assert 40 * 1024 <= total <= 300 * 1024


def _check_answer(answer, expected):
    assert type(answer) is tuple and answer == expected
    assert len(repr(answer).encode("ascii")) < 1024 * 1024
    for frame in answer:
        assert type(frame) is tuple
        assert tuple(map(type, frame)) == (int, int, int, str)


def _compare(payload, engines, hand=None):
    expected = _reference(payload)
    if hand is not None:
        assert expected == hand
    _check_answer(example.direct(payload), expected)
    for engine in engines:
        _check_answer(example.integrated(engine, payload), expected)
    return expected


def _edges(engines):
    sizes = (0, 4, 7) + (1,) * 13
    frames = (
        (b"\x10\x00\x20\x10", 1, 65537),
        (b"\x10\x00\x10", 1, 65537),
        (b"\x10\x00\x20", 1, 65537),
        (b"\x10\x00", 2, 65537),
        (b"\x10\x00", 1, 65536),
        (b"", 1, 65537),
        (b"\x0f", 1, 65537),
        (b"\x00\x20\x20", 2, 65537),
        (b"\x10\x00\x20\x20", 2, 65537),
        (bytes((16, 32)), 1, 65537),
        (bytes((32, 16)), 1, 65537),
    )
    hand = ((19, 1, 2, "split"), (7, 1, 2, "append"), (14, 2, 6, "defer"),
            (6, 1, 9, "append"), (6, 1, 1, "append"), (0, 0, 6, "append"),
            (16, 0, 6, "split"), (10, 2, 2, "append"), (15, 2, 2, "defer"),
            (13, 2, 6, "defer"), (13, 1, 2, "append"))
    _compare((sizes, tuple(f + (15,) for f in frames)), engines, hand)
    for old_frame, new_frame in zip(frames, frames[1:]):
        old, new = old_frame[0], new_frame[0]
        a, b, p, q = engines[-1].bounds(old, new)
        assert a == p and old[:a] + new[p:q] + old[b:] == new
        assert a == min(len(old), len(new)) or old[a] != new[a]
        assert a == b or p == q or old[b - 1] != new[q - 1]
    # A change at the start affects a charge beyond a long run of masks.
    gap = bytes(2400)
    all_codes = bytes(range(256)) * 10
    queues = (b"\x10" + gap + b"\x10", b"\x20" + gap + b"\x10",
              gap + b"\x10", gap, b"", all_codes, all_codes[1:], all_codes + b"\xff")
    _compare((sizes, tuple((q, 1, 65536, 32000) for q in queues)), engines)


def main():
    text = example.label()
    assert type(text) is str and 1 <= len(text) <= 70 and text.isascii()
    assert all(c.isalnum() or c in " -" for c in text)
    engines = (Accelerator(verify=True), Accelerator(strategy="direct"),
               Accelerator(strategy="reuse", capacity=3, verify=True), Accelerator())
    _edges(engines)
    previous = {}
    for seed in (1, 2):
        jobs = example.inputs(seed)
        assert type(jobs) is dict and tuple(jobs) == ("local", "turnover")
        assert jobs == example.inputs(seed)
        for key, payload in jobs.items():
            _check_payload(payload)
            if key in previous:
                assert previous[key][1] != payload[1]
            previous[key] = payload
            answers = _compare(payload, engines)
            print(seed, key, "jobs", sum(len(frame[0]) for frame in payload[1]),
                  "repr bytes", len(repr(payload)),
                  "actions", tuple(sorted({row[-1] for row in answers})))
        assert jobs == example.inputs(seed)


if __name__ == "__main__":
    main()
