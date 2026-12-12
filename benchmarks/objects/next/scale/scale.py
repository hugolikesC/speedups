"""Deterministic flat-record scale diagnostic. No imports or external data."""

_ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ.-_"
_UNICODE = ("école déjà ", "東京の駅 ", "🌇庭のcafé ")
_ESCAPES = ('"', "\\", "\n", "\t")
_SCALARS = (None, False, 0, True, 1, -1, 99, -100, 9999, 10000,
            2**53 + 1, -(1 << 63), (1 << 63) - 1, "", "A", "é",
            "東京", "🌇", "a\0b", 'one"\ntwo\\')


def _plain(n, i):
    start = (19 * i) % len(_ALPHABET)
    text = _ALPHABET[start:] + _ALPHABET[:start]
    return (text * (1 + n // len(text)))[:n]


def _utf8(n, i):
    # Greedily fill n bytes with a non-ASCII pattern, then pad any
    # remaining partial code point with printable single-byte characters.
    pattern = _UNICODE[i % 3]
    q, spare = divmod(n, len(pattern.encode()))
    head = pattern * q
    for letter in pattern:
        width = len(letter.encode())
        if width > spare:
            break
        head += letter
        spare -= width
    return head + _plain(spare, i)


def _payload(kind, n, i):
    if kind == "utf8":
        return _utf8(n, i)
    plain = _plain(n, i)
    if kind == "clean" or not n:
        return plain
    mark = _ESCAPES[i % 4]
    if kind == "early":
        return mark + plain[1:]
    if kind == "late":
        return plain[:-1] + mark
    if kind == "frequent":
        return "".join(mark + plain[k+1:k+8] for k in range(0, n, 8))
    raise ValueError(kind)


def cases() -> dict[str, list[dict]]:
    """Build 24 independent streams in diagnostic order, with fresh plain dicts."""
    streams = {}
    for center in (8, 16, 32):
        streams[f"clean-{center}"] = [
            {"s": _plain(center - 8 + i % 17, i)} for i in range(17 * 16)
        ]
    for kind in ("frequent", "utf8"):
        streams[f"{kind}-short"] = [
            {"s": _payload(kind, i % 65, i)} for i in range(65 * 4)
        ]
    streams["unicode-keys"] = [
        {(text * n)[:n]: (other * n)[:n]}
        for _ in range(4)
        for text, other in zip(_UNICODE, _UNICODE[1:] + _UNICODE[:1])
        for n in range(1, 25)
    ]

    for center in (256, 2048, 65536):
        # The largest panel keeps a fixed byte budget with 32 samples.
        offsets = range(-81, 13, 3) if center == 65536 else range(-96, 33)
        for kind in ("clean", "early", "late", "frequent", "utf8"):
            streams[f"{kind}-{center}"] = [
                {"s": _payload(kind, center + offset, i)}
                for i, offset in enumerate(offsets)
            ]

    streams["many-small"] = [
        {f"k{j:03d}": _plain(3, n + j) for j in range(n)}
        for n in range(1, 129)
    ]
    streams["mixed-scalars"] = [
        {f"k{j:03d}": _SCALARS[(i + j) % len(_SCALARS)] for j in range(40)}
        for i in range(128)
    ]
    streams["many-long"] = [
        {f"k{j:03d}": _plain(256, 23 * i + j) for j in range(57 + i % 16)}
        for i in range(64)
    ]
    return streams
