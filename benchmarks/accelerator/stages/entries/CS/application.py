"""Fit copies of a section cover on a printing sheet cut into rows."""

# One extra pica lets every cell include the gap after it, even at the edge.
_ACROSS = 109
_DOWN = 145


def label():
    return "Section covers per sheet with mixed row orientations"


def make(seed, n, k):
    records = []
    for i in range(n):
        # The stride is coprime to the number of possible size tags.
        index = (173 * seed + 269 * (i % k)) % (92 * 92)
        w, h = divmod(index, 92)
        tag = f"{w + 8:02d}{h + 8:02d}".encode("ascii")
        section = (seed + i) & 65535
        records.append((int.from_bytes(tag, "big") << 16) | section)
    return tuple(records)


def prepare(item):
    """Recover the four ASCII digits of the printer's width and height tag."""
    return (item >> 16).to_bytes(4, "big")


def _rows(a, b, tall, short):
    """Try each number of tall rows and fill remaining space with short rows."""
    best = (_DOWN // a) * short
    if tall == short:
        return best
    space = _DOWN - b
    placed = tall
    while space >= 0:
        total = placed + (space // a) * short
        if total > best:
            best = total
        placed += tall
        space -= b
    return best


def finish(value):
    a = int(value[:2]) + 1
    b = int(value[2:]) + 1
    if a > b:
        a, b = b, a
    return _rows(a, b, _ACROSS // a, _ACROSS // b)


def fast(items):
    counts = {}
    answers = []
    for item in items:
        tag = item >> 16
        copies = counts.get(tag)
        if not copies:  # Each legal trim size fits at least once.
            # Each low byte of a digit pair becomes ten times its tens
            # digit plus its units digit. No sum can carry to another byte.
            digits = tag - 0x30303030
            pairs = digits + 10 * (digits >> 8)
            a = ((pairs >> 16) & 255) + 1
            b = (pairs & 255) + 1
            if a > b:
                a, b = b, a
            tall = _ACROSS // a
            short = _ACROSS // b

            # One more tall row displaces either floor(b / a) short rows
            # or one more. Check both bounds before considering mixtures.
            gain = tall - (b // a) * short
            if gain <= 0:
                copies = (_DOWN // a) * short
            elif gain >= short:
                rows, space = divmod(_DOWN, b)
                copies = rows * tall + (space // a) * short
            else:
                copies = _rows(a, b, tall, short)

            # Rotating the size tag leaves the same two permitted row types.
            counts[tag] = copies
            counts[((tag & 65535) << 16) | (tag >> 16)] = copies
        answers.append(copies)
    return tuple(answers)
