"""Count extra pages for reading packets drawn from a library anthology."""


def label():
    return "Reading list pages missing from the starter packet"


def unique(seed, n):
    """Combine two section choices with two possible starter packet sizes."""
    def excerpt(section, length):
        start = 12 * (section % 64) + 1
        return b"%d-%d" % (start, min(768, start + length - 1))

    def note(section):
        return b"%d" % (12 * (section % 64) + 12)

    # Five independent offsets choose cross-readings and reference pages.
    u, v, w, x, y = (((seed - 1) >> shift) % 64 for shift in (0, 6, 12, 18, 24))
    plans = []
    for i in range(n):
        # Odd stride visits all 64 x 64 x 2 choices once before repeating.
        choice = (i * 1777 + seed) % 8192
        a, b = choice % 64, (choice // 64) % 64
        opening = 3 if choice < 4096 else 6
        reading = (excerpt(a, 12), excerpt(b, 7 + b % 6),
                   excerpt(a + 1 + u, 13 + a % 9), excerpt(b - 1 + v, 4 + b % 5),
                   note(a + b + w))
        starter = (excerpt(a, opening), excerpt(a - 1 + x, 6), note(a + 1 + y))
        plans.append(b",".join(reading) + b";" + b",".join(starter))
    return tuple(plans)


def convert(item):
    """Each bit represents one page. A repeated assignment counts only once."""
    sheets = []
    for side in item.split(b";"):
        pages = 0
        if side:
            for term in side.split(b","):
                left, dash, right = term.partition(b"-")
                first = int(left)
                last = int(right) if dash else first
                pages |= ((1 << (last - first + 1)) - 1) << (first - 1)
        sheets.append(pages)
    return (sheets[0] & ~sheets[1]).bit_count()


def fast(items):
    """Share both complete page lists and individual spans within this call."""
    if len(items) < 2:
        return tuple(map(convert, items))
    answers = dict.fromkeys(items)
    if len(answers) == 1:
        return (convert(items[0]),) * len(items)

    lists = {b"": 0}
    spans = {}

    def coverage(side):
        found = lists.get(side)
        if found is not None:
            return found
        pages = 0
        for term in side.split(b","):
            bits = spans.get(term)
            if bits is None:
                left, dash, right = term.partition(b"-")
                start = int(left) - 1
                stop = int(right) if dash else start + 1
                bits = spans[term] = (1 << stop) - (1 << start)
            pages |= bits
        lists[side] = pages
        return pages

    for item in answers:
        reading, starter = item.split(b";")
        answers[item] = (coverage(reading) & ~coverage(starter)).bit_count()
    if len(answers) == len(items):
        return tuple(answers.values())
    return tuple(map(answers.__getitem__, items))
