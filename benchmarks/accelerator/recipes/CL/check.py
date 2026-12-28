"""Check floor plan highlights against hand positions and a fresh scan."""

import re

import example
from speedups.accelerator import Accelerator


def check_reply(payload, replies):
    assert type(replies) is tuple and len(replies) == len(payload)
    assert len(repr(replies).encode("utf-8")) < 2**20
    for document, reply in zip(payload, replies):
        assert type(reply) is tuple and len(reply) <= 5
        seen = set()
        for location in reply:
            assert type(location) is tuple and len(location) == 3
            start, end, station = location
            assert type(start) is type(end) is int and 0 <= start < end <= len(document)
            assert type(station) is str and re.fullmatch(r"F[1-6]-[0-9]{2}", station)
            marker = document[start:end]
            assert marker.startswith("PREP[") and marker.endswith(" at " + station + "]")
            assert start not in seen
            seen.add(start)


def compare(payload, hand=None):
    assert type(payload) is tuple and 8 <= len(payload) <= 32
    assert all(type(doc) is str for doc in payload)
    assert len(repr(payload).encode("utf-8")) < 2 * 2**20
    expected = example.direct(payload)
    check_reply(payload, expected)
    if hand is not None:
        assert expected == hand
    else:
        assert all(len(reply) == 5 for reply in expected)
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        actual = example.integrated(engine, payload)
        check_reply(payload, actual)
        assert actual == expected


def hand_check():
    rows = (
        "PREP[HOLD 6 by 09:30 at F1-01]",
        "PREP[ROOM 20 by 09:30 at F3-02]",
        "PREP[LABEL 8 by 09:17 at F2-03]",
        "PREP[HOLD 2 by 09:05 at F1-04]",
        "PREP[ROOM 2 by 10:00 at F4-05]",
        "PREP[LABEL 9 by 09:23 at F6-06]",
        "PREP[HOLD 6 by 09:30 at F1-07]",
    )
    page = "\n".join(rows)
    # Latest starts in row order are 09:15, 09:12, 09:11, 08:58,
    # 09:51, 09:15 and 09:15. Within a quarter, text order wins.
    best = ((95, 125, "F1-04"), (31, 62, "F3-02"), (63, 94, "F2-03"),
            (0, 30, "F1-01"), (157, 188, "F6-06"))
    shifted = tuple((start + 2, end + 2, site) for start, end, site in best)
    bad = ("X" + rows[0] + "\n" + rows[1].replace("09:30", "24:00")
           + "\n" + rows[2].replace(" 8 by", " 0 by"))
    documents = (page, "✓ " + page, page.replace("F1-04", "F6-42"),
                 page.replace("PREP", "DONE"), rows[0], rows[0] + "\n" + rows[0],
                 bad, "", page)
    expected = (best, shifted, ((95, 125, "F6-42"),) + best[1:], (),
                ((0, 30, "F1-01"),), ((0, 30, "F1-01"), (31, 61, "F1-01")),
                (), (), best)
    compare(documents, expected)


def main():
    title = example.label()
    assert type(title) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,70}", title)
    hand_check()
    previous = {}
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed)
        assert streams["local"] != streams["turnover"]
        for name, payload in streams.items():
            assert payload != previous.get(name)
            assert 40 * 1024 <= sum(len(doc.encode("utf-8")) for doc in payload) <= 300 * 1024
            assert len(repr(payload).encode("utf-8")) < 250 * 1024
            if name == "local":
                assert 1 < len(set(payload)) < len(payload)
            else:
                assert len(set(payload)) == len(payload)
            compare(payload)
        previous = streams


if __name__ == "__main__":
    main()
