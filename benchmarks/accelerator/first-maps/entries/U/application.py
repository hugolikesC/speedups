"""Canonical accession codes for a reading list import."""


def label():
    return "Uppercase library accession codes for reading lists"


def unique(seed, n):
    branches = (b"North", b"central", b"West", b"annex")
    media = (b"book", b"Map", b"Zine", b"audio")
    base = seed * 10000
    return tuple(
        b"%s/%s-%014d" % (
            branches[(seed + i) % len(branches)],
            media[(seed + i // len(branches)) % len(media)],
            base + i,
        )
        for i in range(n)
    )


def convert(item):
    return item.upper()


def fast(items):
    n = len(items)
    if n >= 16 and items[0] == items[-1] == items[n // 2]:
        # Confirm the whole batch before sharing one immutable result.
        if items.count(items[0]) == n:
            return (items[0].upper(),) * n
    return tuple(map(bytes.upper, items))
