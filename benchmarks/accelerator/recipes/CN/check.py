"""Check the complete ordered dispatch board after every report revision."""

import re

import example
from speedups.accelerator import Accelerator


def check_input(payload):
    assert type(payload) is tuple and 8 <= len(payload) <= 32
    assert len(repr(payload).encode("ascii")) < 2 << 20
    for frame in payload:
        assert type(frame) is tuple and len(frame) == 2
        report, tickets = frame
        assert type(report) is bytes and type(tickets) is tuple
        assert all(re.fullmatch(rb"[a-z]+_[A-Za-z]+", word) for word in report.split())
        ids = set()
        for ticket in tickets:
            assert type(ticket) is tuple and len(ticket) == 3
            serial, queue, quantity = ticket
            assert type(serial) is int and serial not in ids
            assert type(queue) is str and re.fullmatch(r"[a-z]+_[A-Za-z]+", queue)
            assert type(quantity) is int and quantity > 0
            ids.add(serial)


def check_output(payload, replies):
    assert type(replies) is tuple and len(replies) == len(payload)
    assert len(repr(replies).encode("ascii")) < 1 << 20
    for (_, tickets), board in zip(payload, replies):
        assert type(board) is tuple and len(board) == len(tickets)
        for ticket, row in zip(tickets, board):
            assert type(row) is tuple and len(row) == 2
            assert type(row[0]) is int and row[0] == ticket[0]
            assert type(row[1]) is str and row[1]


def verify(payload, hand=None):
    check_input(payload)
    expected = example.direct(payload)
    check_output(payload, expected)
    if hand is not None:
        assert expected == hand
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        got = example.integrated(engine, payload)
        check_output(payload, got)
        assert got == expected


def hand_check():
    tickets = ((1, "label_North", 24), (2, "hold_South", 4), (3, "room_Annex", 12),
               (4, "room_Annex", 13), (5, "hold_South", 5), (6, "label_West", 1),
               (7, "label_North", 25))
    first = b"hold_South room_Annex hold_South label_West hold_South room_Annex label_North"
    second = b"room_Annex hold_South label_West label_West label_North"
    a = ((1, "Relief C / Print shelf labels"), (2, "Relief A / Pull holds"),
         (3, "Relief B / Book room"), (4, "Events office / Book room"),
         (5, "Collections office / Pull holds"), (6, "West desk / Print shelf labels"),
         (7, "Print room / Print shelf labels"))
    b = ((1, "Relief B / Print shelf labels"), (2, "Relief C / Pull holds"),
         (3, "Annex desk / Book room"), a[3], a[4],
         (6, "Relief A / Print shelf labels"), a[6])
    empty = ((1, "Relief A / Print shelf labels"), (2, "South desk / Pull holds"),
             b[2], a[3], a[4], a[5], a[6])
    payload = ((first, tickets), (first.replace(b" ", b"\n\t"), tickets[::-1]),
               (second, tickets), (b"", tickets), (second, ()), (second, tickets),
               (first, tickets), (first, tickets))
    verify(payload, (a, a[::-1], b, empty, (), b, a, a))


def main():
    name = example.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,70}", name)
    hand_check()
    previous = None
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams["local"] != streams["turnover"]
        assert streams == example.inputs(seed)
        for mode, payload in streams.items():
            assert previous is None or previous[mode] != payload
            verify(payload)
            print(seed, mode, len(payload), "frames", sum(len(d) for d, _ in payload),
                  "report bytes", sum(len(t) for _, t in payload), "tickets")
        assert streams == example.inputs(seed)
        previous = streams
    print("PASS hand check and both streams in four accelerator configurations")


if __name__ == "__main__":
    main()
