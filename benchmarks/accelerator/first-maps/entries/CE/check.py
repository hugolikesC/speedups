"""Check the fixed suffix independently by splitting extension and channel."""

import application


def compare(items):
    expected = tuple(name.rsplit(".", 2)[1] for name in items)
    regular = tuple(map(application.convert, items))
    batch = application.fast(items)
    assert type(batch) is tuple
    assert batch == regular == expected
    for values in (regular, batch):
        assert all(type(tag) is str and tag in ("M", "L", "R") for tag in values)


def main():
    title = application.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title
    hand = ("Room.2.R.wav", "Paper.M.wav", "Room.2.L.wav", "Room.2.R.wav")
    assert application.convert("Paper.M.wav") == "M"
    assert application.fast(hand) == ("R", "M", "L", "R")
    compare(hand)
    compare(())
    sessions = []
    for seed in (1, 2):
        for n in (0, 1, 2, 7, 63, 97, 512, 8192):
            items = application.unique(seed, n)
            assert type(items) is tuple and len(items) == len(set(items)) == n
            assert items == application.unique(seed, n)
            for name in items:
                assert type(name) is str and 1 <= len(name) <= 96
                assert name.isascii() and name.isprintable()
                assert name.endswith((".M.wav", ".L.wav", ".R.wav"))
            compare(items)
            compare(items[::-1])
            compare(items[1::2] + items[::2])
        sessions.append(items)

    first, second = sessions
    assert set(first).isdisjoint(second)
    mixed = second[::7] + first[19::-1] + second[::7] + first[-4:] * 25
    compare(mixed)
    compare((second[0],) * 8192)
    compare(first)


if __name__ == "__main__":
    main()
