"""Compare the vocabulary of benchmark reports and nearby documentation."""


def _pages(docs):
    live = tuple(i for i, (_, body, _) in enumerate(docs) if body)
    n = len(live)
    bands = min(64, (n + 1) // 2)
    hints = ("bench", "compar", "performance", "result", "timing")
    start = 0
    for number in range(1, bands + 1):
        stop = (number * n + bands - 1) // bands
        band = live[start:stop]
        start = stop
        pos = 0
        for offset, index in enumerate(band):
            path = docs[index][0].lower()
            if any(hint in path for hint in hints):
                pos = offset
                break
        anchor = band[pos]
        yield docs[anchor][1]
        if len(band) == 1:
            continue

        # IDs between the two ends are in the same path band if nonempty.
        neighbor = band[pos + 1] if pos + 1 < len(band) else band[pos - 1]
        for target in docs[anchor][2]:
            if target != anchor and band[0] <= target <= band[-1] and docs[target][1]:
                neighbor = target
                break
        yield docs[neighbor][1]


def _prefix(body, limit):
    # Do not split a UTF-8 character at the byte limit.
    end = min(limit, len(body))
    while 0 < end < len(body) and (body[end] & 0xC0) == 0x80:
        end -= 1
    return body[:end].lower()


def build(docs):
    """Return concatenated page prefixes and eight literal scans per page."""
    terms = (
        b"baseline", b"median", b"compared", b"versus",
        b"faster", b"slower", b"speedup", "×".encode("utf-8"),
    )
    pages = tuple(_pages(docs))
    if not pages:
        return b"", ()
    limit = 128_000 // len(pages)
    parts = tuple(_prefix(page, limit) for page in pages)
    requests = []
    left = 0
    for part in parts:
        right = left + len(part)
        requests.extend((left, right, word) for word in terms)
        left = right
    return b"".join(parts), tuple(requests)
