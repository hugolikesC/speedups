"""Image transfer for a guided tour through an interactive catalogue."""


def generate(seed, n, m, horizon):
    """Build pages, their default links and replay requests."""
    mask = (1 << 64) - 1
    word = seed & mask

    def pick(limit):
        nonlocal word
        word = (2862933555777941757 * word + 3037000493) & mask
        return (word * limit) >> 64

    covers = []
    banners = []
    images = []
    # One cover followed by the products in its collection. Avoid leaving
    # a very short final collection when more than one is needed.
    while len(images) < n:
        remaining = n - len(images)
        size = 7 + pick(31)
        if remaining < size + 5:
            size = remaining
        covers.append(len(images))
        banners.append(20000 + pick(90001))
        images.append(60000 + (size - 1) * (4000 + pick(5001)))
        for _ in range(size - 1):
            images.append(85000 + pick(420001))

    sections = len(covers)
    covers.append(n)
    links = [0] * n
    costs = [0] * n
    for section in range(sections):
        front, stop = covers[section], covers[section + 1]
        for page in range(front, stop - 1):
            # The cover opens a featured item. Product pages usually
            # advance in print order, sometimes pointing to a related item.
            if page == front:
                dest = front + 1 + pick(min(4, stop - front - 1))
            elif stop - front > 3 and pick(14) == 0:
                dest = front + 1 + pick(stop - front - 2)
                if dest >= page:
                    dest += 1
            else:
                dest = page + 1
            links[page] = dest
            costs[page] = images[dest]

        # A collection ends on a link to the next or a promoted collection.
        target = (section + 1) % sections
        if sections > 2 and pick(4) == 0:
            target = pick(sections - 1)
            if target >= section:
                target += 1
        last = stop - 1
        dest = covers[target]
        links[last] = dest
        if dest != last:
            costs[last] = images[dest]
            if target != section:
                costs[last] += banners[target]

    # Readers enter via section covers, featured items or shared page links.
    entries = []
    for _ in range(m):
        channel = pick(5)
        if channel < 3:
            cover = covers[pick(sections)]
            entries.append(cover if channel < 2 else links[cover])
        else:
            entries.append(pick(n))

    floor = horizon // 2
    width = horizon - floor + 1
    requests = tuple(
        (entry, horizon if i == 0 else floor + pick(width))
        for i, entry in enumerate(entries)
    )
    return tuple(links), tuple(costs), requests


def direct(nxt, cost, queries):
    """Return the page reached and bytes fetched after each replay."""
    out = []
    append = out.append
    for page, clicks in queries:
        transferred = 0
        for _ in range(clicks):
            transferred += cost[page]
            page = nxt[page]
        append((page, transferred))
    return tuple(out)
