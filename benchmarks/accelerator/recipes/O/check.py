"""Run the dispatch example against complete replies in every requested mode."""

from re import fullmatch

import example
from speedups.accelerator import Accelerator


def immutable(value):
    if type(value) is tuple:
        for item in value:
            immutable(item)
    else:
        assert type(value) in (str, bytes, int, bool, type(None))


def verify(payload, expected):
    immutable(payload)
    immutable(expected)
    (catalog, initial, k), frames = payload
    assert type(expected) is tuple and len(expected) == len(frames)
    assert len(repr(expected).encode()) < 1024 * 1024
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        observed = example.integrated(engine, payload)
        immutable(observed)
        assert observed == expected
    names = [row[0] for row in catalog]
    codes = {name.encode("ascii"): name for name in names}
    assert len(codes) == len(names)
    requirements = {name: (tool, blocks) for name, tool, blocks in catalog}
    state = dict(initial)
    for (ledger, updates), answer in zip(frames, expected):
        assert type(answer) is tuple and len(answer) == k
        assert len(dict(updates)) == len(updates)
        state.update(updates)
        # Independently check the ticket grammar and catalog-order tie break.
        frequency = dict.fromkeys(names, 0)
        numbers = set()
        for line in ledger.splitlines():
            ticket, material = line.split(b"\t")
            assert ticket.isdigit() and ticket not in numbers
            numbers.add(ticket)
            frequency[codes[material]] += 1
        assert sum(n > 0 for n in frequency.values()) >= k
        winners = sorted(names, key=lambda name: -frequency[name])[:k]
        assert [name for name, _ in answer] == winners
        assert all(type(name) is str and type(card) is str for name, card in answer)
        # Reconstruct availability by counting open slots one at a time.
        for name, card in answer:
            location = state[name]
            if location is None:
                assert card == "Restock"
                continue
            tool, blocks = requirements[name]
            calendar = state[tool]
            assert len(calendar) == 16 and set(calendar) <= set(b".X")
            run = 0
            for end, slot in enumerate(calendar, 1):
                run = run + 1 if slot == ord(".") else 0
                if run == blocks:
                    start = end - blocks
                    clock = f"{9 + start // 2:02d}:" + ("30" if start % 2 else "00")
                    assert card == f"Pick from {location} for {tool} at {clock}"
                    break
            else:
                assert card == f"Hold in {location} until {tool} opens"


def hand_check():
    catalog = (("pine_board", "panel saw", 2), ("birch_ply", "panel saw", 2),
               ("linen", "sewing machine", 1), ("canvas", "sewing machine", 1))
    full = b"X" * 16
    initial = (("pine_board", "B2"), ("birch_ply", "B2"), ("linen", None),
               ("canvas", "B4"), ("panel saw", b".X.." + b"X" * 12),
               ("sewing machine", full))
    first = b"1\tpine_board\n2\tbirch_ply\n3\tlinen\n4\tbirch_ply\n5\tcanvas\n"
    second = first.replace(b"4\tbirch_ply", b"4\tlinen")
    third = second.replace(b"pine_board", b"canvas")
    frames = (
        (first, ()),
        (first, (("panel saw", full), ("sewing machine", b"XXX" + b"." * 13))),
        (second, (("linen", "B4"), ("pine_board", None))),
        (third, (("panel saw", b"X" * 14 + b".."), ("sewing machine", b"." * 16))),
    )
    payload = ((catalog, initial, 3), frames)
    saw = "Pick from B2 for panel saw at 10:00"
    hold = "Hold in B2 until panel saw opens"
    sew = "Pick from B4 for sewing machine at 09:00"
    expected = (
        (("birch_ply", saw), ("pine_board", saw), ("linen", "Restock")),
        (("birch_ply", hold), ("pine_board", hold), ("linen", "Restock")),
        (("linen", "Pick from B4 for sewing machine at 10:30"),
         ("pine_board", "Restock"), ("birch_ply", hold)),
        (("linen", sew), ("canvas", sew),
         ("birch_ply", "Pick from B2 for panel saw at 16:00")),
    )
    assert example.direct(payload) == expected
    verify(payload, expected)


def main():
    assert fullmatch("[A-Za-z0-9 -]{1,70}", example.label())
    hand_check()
    seen = []
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed)
        for kind, payload in streams.items():
            assert payload not in seen
            seen.append(payload)
            _, frames = payload
            assert 8 <= len(frames) <= 32
            size = len(repr(payload).encode())
            assert size < 2 * 1024 * 1024
            byte_count = sum(len(ledger) for ledger, _ in frames)
            assert 40 * 1024 <= byte_count <= 300 * 1024
            expected = example.direct(payload)
            verify(payload, expected)
            print(seed, kind, len(frames), "frames,", byte_count, "ledger bytes,",
                  size, "payload repr bytes,", len(repr(expected).encode()), "reply repr bytes")
        assert streams == example.inputs(seed)
    print("All dispatch cards and input checks passed.")


if __name__ == "__main__":
    main()
