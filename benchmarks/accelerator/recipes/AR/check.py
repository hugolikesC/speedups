"""Check the card text and exact highlight ranges in each strategy."""

import re

import example
from speedups.accelerator import Accelerator


def hand_case():
    setup = (
        ("run_R1", ("R", 0, 8 * 3600, "Meet at Platform 2B.")),
        ("via_R", 0), ("dwell_R", 30),
        ("path_R_0", ((0, 1, 2), (90, 90))),
        ("path_R_1", ((0, 2), (240,))),
        ("label_0", "Tin"), ("label_1", "Mill"), ("label_2", "Oak"),
        ("platform_0_0", "1"), ("platform_1_0", "2A"), ("platform_2_0", "3"),
        ("platform_0_1", "4"), ("platform_1_1", "5"), ("platform_2_1", "12A"),
    )
    frames = (
        ((), ("R1",)),
        ((("dwell_R", 31),), ("R1",)),
        ((("path_R_1", ((0, 2), (300,))),), ("R1", "R1")),
        ((("via_R", 1), ("platform_2_0", "4A")), ()),
        ((), ("R1",)),
        ((("label_1", "Mill Halt"),), ("R1",)),
        ((("via_R", 0), ("platform_2_0", "3"), ("label_1", "Mill")), ("R1",)),
        ((("run_R1", ("R", 1, 86370, None)), ("dwell_R", 30),
          ("path_R_0", ((0, 1, 2), (90, 180)))), ("R1",)),
    )
    normal = (
        "R1 to Oak\n08:00 Tin Platform 1\n08:02 Mill Platform 2A\n"
        "08:04 Oak Platform 3\nMeet at Platform 2B.",
        (((20, 30), "1", None), ((42, 53), "2", "A"),
         ((64, 74), "3", None), ((83, 94), "2", "B")),
    )
    bypass = (
        "R1 to Oak\n08:00 Tin Platform 1\n08:05 Oak Platform 4A\nMeet at Platform 2B.",
        (((20, 30), "1", None), ((41, 52), "4", "A"), ((61, 72), "2", "B")),
    )
    reverse = (
        "R1 to Tin\n00:00 Oak Platform 12A\n00:03 Mill Platform 5\n00:05 Tin Platform 4",
        (((20, 32), "12", "A"), ((44, 54), "5", None), ((65, 75), "4", None)),
    )
    expected = ((normal,), (normal,), (normal, normal), (), (bypass,), (bypass,),
                (normal,), (reverse,))
    return (setup, frames), expected


def plain(value):
    if type(value) is tuple:
        for item in value:
            plain(item)
    else:
        assert type(value) in (str, bytes, int, bool, type(None))


def check_reply(frames, result):
    plain(result)
    assert type(result) is tuple and len(result) == len(frames)
    assert len(repr(result).encode()) < 1024 * 1024
    for (_, codes), cards in zip(frames, result):
        assert type(cards) is tuple and len(cards) == len(codes)
        for code, (text, marks) in zip(codes, cards):
            assert type(text) is str and text.startswith(code + " to ")
            assert type(marks) is tuple and marks
            previous = 0
            for (start, end), number, bay in marks:
                assert type(start) is int and type(end) is int
                assert previous <= start < end <= len(text)
                assert type(number) is str and bay in (None, "A", "B")
                assert text[start:end] == "Platform " + number + (bay or "")
                previous = end


def compare(payload, expected=None):
    plain(payload)
    before = repr(payload)
    assert len(before.encode()) < 2 * 1024 * 1024
    _, frames = payload
    assert 8 <= len(frames) <= 32
    reference = example.direct(payload)
    check_reply(frames, reference)
    if expected is not None:
        assert reference == expected, reference
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        result = example.integrated(engine, payload)
        check_reply(frames, result)
        assert result == reference
    assert repr(payload) == before
    return len(before.encode()), len(repr(reference).encode())


def main():
    assert re.fullmatch(r"[a-zA-Z0-9 -]{1,70}", example.label())
    compare(*hand_case())
    previous = None
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert tuple(streams) == ("local", "turnover")
        assert repr(streams) == repr(example.inputs(seed))
        assert streams["local"] != streams["turnover"]
        for name, payload in streams.items():
            if previous is not None:
                assert payload != previous[name]
            count = sum(len(codes) for _, codes in payload[1])
            assert 500 <= count <= 5000
            size, answer_size = compare(payload)
            print(seed, name, count, "cards,", size, "input bytes,", answer_size, "reply bytes")
        previous = streams
    print("All checks passed")


if __name__ == "__main__":
    main()
