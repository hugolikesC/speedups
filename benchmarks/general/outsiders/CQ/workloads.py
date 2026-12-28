"""Capacity shortfalls across a fleet of document rendering workers."""

from random import Random


def label():
    return ("Extra render workers needed as queues and site reports change",
            "Render capacity planning from separate nightly peak snapshots")


def _live(pick):
    # Site-major order. Each site has a separate pool for each job class.
    sites, classes = 8, 12
    state = bytearray()
    for _ in range(sites * classes):
        target = 8 + pick(40)
        state.extend((target + pick(11) - 5, pick(4), target))
    history = [bytes(state)]
    for tick in range(31):
        # A batch of documents arrives or is cancelled across several sites.
        category = pick(classes)
        sign = -1 if pick(3) == 0 else 1
        for site in range(sites):
            i = 3 * (site * classes + category)
            demand = state[i + 2] + sign * pick(9)
            state[i + 2] = max(0, min(255, demand))

        # The next site reports completed starts, retirements and new starts.
        start = 3 * classes * (tick % sites)
        for i in range(start, start + 3 * classes, 3):
            ready = state[i] + state[i + 1]
            demand = state[i + 2]
            if ready > demand + 2:
                ready -= 2
            state[i] = min(255, ready)
            state[i + 1] = 2 if ready < demand else 0
        history.append(bytes(state))
    return tuple(history)


def _peaks(pick):
    # Each snapshot comes from a different night with its own mix of work.
    history = []
    for _ in range(24):
        demand = [16 + pick(80) for _ in range(12)]
        page = bytearray()
        for _ in range(8):
            capacity = 12 + pick(60)
            for target in demand:
                page.extend((capacity + pick(24), pick(12), target + pick(32)))
        history.append(bytes(page))
    return tuple(history)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(n * draw())

    return {"ordinary": ("stock", _live(pick)), "adverse": ("stock", _peaks(pick))}


def special(payload):
    """Evaluate independent 24-bit lanes using Python integer arithmetic."""
    tag, pages = payload
    if tag == "time":
        return tuple("".join(f"{v // 60:02d}:{v % 60:02d}"
                             for v in (a + 256 * b for a, b in zip(page[::2], page[1::2])))
                     .encode("ascii") for page in pages)
    if tag not in ("stock", "rgb"):
        raise ValueError(tag)

    width = -1
    answers = []
    for page in pages:
        if len(page) != width:
            width = len(page)
            ones = int.from_bytes(b"\x01\x00\x00" * (width // 3), "little")
            mask = 255 * ones
            guard = ones << 9
        data = int.from_bytes(page, "little")
        a = data & mask
        b = (data >> 8) & mask
        c = (data >> 16) & mask
        if tag == "stock":
            # Every lane is in [2, 767]. Bit 9 is set iff c >= a + b.
            biased = (guard | c) - a - b
            positive = ((biased >> 9) & ones) * 255
            answers.append((biased & positive).to_bytes(width, "little")[::3])
        else:
            total = 77 * a + 150 * b + 29 * c + 128 * ones
            answers.append(total.to_bytes(width, "little")[1::3])
    return tuple(answers)
