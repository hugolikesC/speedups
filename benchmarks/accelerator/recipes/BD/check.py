"""Check museum staffing answers without measuring execution time."""

import example
from speedups.accelerator import Accelerator


ROOMS = ("Prints", "Ceramics", "Textiles", "Metalwork")
JOBS = ("catalogue", "labels", "display")


def plain(value):
    if type(value) is tuple:
        for part in value:
            plain(part)
    else:
        assert type(value) in (bytes, str, int)


def check_replies(payload, expected):
    answers = [example.direct(payload)]
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True),
                   Accelerator(strategy="reuse", verify=True)):
        answers.append(example.integrated(engine, payload))
    for answer in answers:
        plain(answer)
        assert answer == expected
        assert len(repr(answer).encode()) < 1024**2
    return len(repr(expected).encode())


def hand_check():
    cards = (b"1000 CLD | etching\n1001 C-- | print\n",
             b"2000 --D | bowl\n", b"", b"")
    labels = b"".join(b"%04d -L- | etching\n" % i for i in range(1000, 1007))
    sample = cards[0] + labels
    for pos in range(len(sample) + 1):
        left = example._counts(sample[:pos])
        right = example._counts(sample[pos:])
        assert example._merge(left, right) == (2, 8, 1)
    empty = (b"",) * 4
    free = (0,) * 12
    six = (labels.split(b"1006")[0], b"", b"", b"")
    seven = (labels, b"", b"", b"")
    revised = (labels.replace(b"etching", b"print"), b"", b"", b"")
    booked = (0, 10) + free[2:]
    payload = (
        (cards, free), (cards, (16, 20, 7) + free[3:]),
        (six, free), (seven, free), (seven, booked), (revised, booked),
        (cards, (16, 20, 22, 0, 0, 22) + free[6:]), (empty, free),
    )
    expected = (
        (("Prints catalogue", 2), ("Prints labels", 2), ("Prints display", 2)),
        (("Ceramics display", 2), ("Prints display", 1)),
        (("Prints labels", 2),), (("Prints labels", 3),),
        (("Prints labels", 2),), (("Prints labels", 2),), (), (),
    )
    check_replies(payload, expected)


def from_rows(frame):
    docs, bookings = frame
    assert len(docs) == 4 and len(bookings) == 12
    assert all(type(b) is int and b >= 0 for b in bookings)
    work = []
    for room, doc in zip(ROOMS, docs):
        assert type(doc) is bytes
        flags = []
        for line in doc.splitlines():
            prefix, text = line.split(b" | ", 1)
            number, codes = prefix.split()
            assert number.isdigit() and text == text.lower()
            assert len(codes) == 3
            assert all(c in (45, code) for c, code in zip(codes, b"CLD"))
            flags.append(codes)
        c, l, d = (sum(code in row for row in flags) for code in b"CLD")
        minutes = (8 * c, 20 * len(range(0, l, 6)), 10 + 12 * d if d else 0)
        for job, need in zip(JOBS, minutes):
            gap = need - bookings[len(work)]
            work.append((room + " " + job, len(range(0, gap, 15))))
    work.sort(key=lambda item: -item[1])
    return tuple(item for item in work[:3] if item[1])


def main():
    title = example.label()
    assert type(title) is str and 1 <= len(title) <= 70 and title.isascii()
    assert all(c.isalnum() or c in " -" for c in title)
    hand_check()
    previous = []
    for seed in (1, 2):
        batches = example.inputs(seed)
        assert type(batches) is dict and tuple(batches) == ("local", "turnover")
        assert batches == example.inputs(seed)
        for kind, payload in batches.items():
            plain(payload)
            assert type(payload) is tuple and 8 <= len(payload) <= 32
            assert payload not in previous
            previous.append(payload)
            size = len(repr(payload).encode())
            assert size < 2 * 1024**2
            volume = sum(len(doc) for docs, _ in payload for doc in docs)
            assert 40 * 1024 <= volume <= 300 * 1024
            for (before, _), (after, _) in zip(payload, payload[1:]):
                changed = sum(a != b for a, b in zip(before, after))
                assert changed == (1 if kind == "local" else 4)
            expected = tuple(from_rows(frame) for frame in payload)
            reply_size = check_replies(payload, expected)
            assert payload == example.inputs(seed)[kind]
            print(seed, kind, "document bytes", volume, "payload repr", size,
                  "reply repr", reply_size, "distinct replies", len(set(expected)))
    print("Museum checks passed")


if __name__ == "__main__":
    main()
