"""Check queue edits and independent packet previews against literal placement."""

import example
from speedups.accelerator import Accelerator


def _check_types(value):
    if type(value) is tuple:
        for part in value:
            _check_types(part)
    else:
        assert type(value) is int


def _check_stream(payload):
    assert type(payload) is tuple and 8 <= len(payload) <= 32
    assert len(repr(payload).encode()) < 2 * 1024**2
    size = requests = 0
    for index, frame in enumerate(payload):
        assert type(frame) is tuple
        span, data, offers = frame
        assert type(data) is bytes and set(data) <= {1, 2, 3}
        if index:
            assert type(span) is tuple
            begin, end = span
            assert type(begin) is type(end) is int and 0 <= begin <= end <= size
            size -= end - begin
        else:
            assert span is None
        size += len(data)
        assert type(offers) is tuple
        requests += len(offers)
        for offer in offers:
            assert type(offer) is tuple
            branch, counts = offer
            assert type(branch) is bool and type(counts) is tuple
            assert len(counts) == 3 and sum(counts) > 0
            assert all(type(count) is int and count >= 0 for count in counts)
    assert 500 <= requests <= 5000
    return requests


def _place(widths, rows, used):
    for width in widths:
        if used + width > 6:
            rows += 1
            used = 0
        used += width
    return rows, used


def _literal(payload):
    queue = b""
    replies = []
    for span, data, offers in payload:
        if span is None:
            queue = data
        else:
            begin, end = span
            queue = queue[:begin] + data + queue[end:]
        rows, used = _place(queue, 0, 6)
        sheets = (rows + 7) // 8
        previews = []
        for separate, (labels, holds, bookings) in offers:
            tickets = [1] * labels + [2] * holds + [3] * bookings
            total, occupied = _place(tickets, rows, 6 if separate else used)
            previews.append((total - rows, (total + 7) // 8 - sheets, 6 - occupied))
        replies.append((sheets, sheets * 8 - rows, 6 - used, tuple(previews)))
    return tuple(replies)


def _compare(payload, hand_answer=None):
    before = repr(payload)
    expected = _literal(payload)
    if hand_answer is not None:
        assert expected == hand_answer
    assert len(repr(expected).encode()) < 1024**2
    results = [example.direct(payload)]
    for engine in (
        Accelerator(),
        Accelerator(verify=True),
        Accelerator(strategy="direct"),
        Accelerator(strategy="reuse", capacity=3, verify=True),
    ):
        results.append(example.integrated(engine, payload))
    for result in results:
        _check_types(result)
        assert result == expected
    assert repr(payload) == before
    return expected


def _hand():
    offers = ((False, (1, 1, 0)), (True, (0, 0, 3)), (False, (0, 0, 14)))
    original = bytes((1, 2, 3, 1))
    payload = (
        (None, original, offers),
        ((1, 2), bytes((3,)), offers),
        ((0, 0), bytes((3,)) * 12, offers),
        ((0, 16), b"", offers),
        ((0, 0), original, offers),
        ((1, 2), b"", offers),
        ((1, 1), bytes((2,)), offers),
        ((4, 4), b"", offers[::-1]),
    )
    first = (1, 6, 5, ((0, 0, 2), (2, 0, 3), (7, 1, 3)))
    expected = (
        first,
        (1, 6, 2, ((1, 0, 4), (2, 0, 3), (7, 1, 0))),
        (1, 0, 2, ((1, 1, 4), (2, 1, 3), (7, 1, 0))),
        (0, 0, 0, ((1, 1, 3), (2, 1, 3), (7, 1, 0))),
        first,
        (1, 7, 1, ((1, 0, 4), (2, 0, 3), (7, 0, 0))),
        first,
        (1, 6, 5, first[3][::-1]),
    )
    _compare(payload, expected)


def _shift():
    # The long run of labels preserves every shift in strip alignment.
    offers = ((False, (1, 0, 0)), (True, (1, 0, 0)), (False, (1, 0, 0)))
    initial = (None, bytes((1,)) * 4320, offers)
    edits = (((0, 0), bytes((1,)), offers),) * 7
    answers = _compare((initial,) + edits)
    assert tuple(answer[2] for answer in answers) == (0, 5, 4, 3, 2, 1, 0, 5)


def main():
    title = example.label()
    assert type(title) is str and title.isascii() and 1 <= len(title) <= 70
    assert all(c.isalnum() or c in " -" for c in title)
    _hand()
    _shift()
    distinct = set()
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed)
        for name, payload in streams.items():
            requests = _check_stream(payload)
            assert payload not in distinct
            distinct.add(payload)
            expected = _compare(payload)
            print(seed, name, len(payload), "frames", requests, "packets",
                  len(repr(payload).encode()), "input bytes",
                  len(repr(expected).encode()), "reply bytes")
    print("PASS hand example, suffix shifts and four streams, literal packing, direct and four engines")


if __name__ == "__main__":
    main()
