"""Preview automatic advances on photo frames with saved album preferences."""


def generate(seed, n, m, horizon):
    """Compile synthetic album preferences into next-photo and duration tables."""
    state = (69069 * seed + 1) % 4294967296

    def draw(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) % 4294967296
        return state * limit // 4294967296

    # Library IDs are independent of the order in which photos were taken.
    order = list(range(n))
    for i in range(n - 1, 0, -1):
        j = draw(i + 1)
        order[i], order[j] = order[j], order[i]

    nxt = [0] * n
    cost = [0] * n
    covers = []
    selected = []
    begin = 0
    while begin < n:
        length = 8 + draw(40) if draw(4) else 48 + draw(200)
        end = min(n, begin + length)
        if n - end < 5:
            end = n
        album = order[begin:end]
        begin = end
        if draw(2):
            album.reverse()

        # Show all, favorites, horizontal shots or vertical shots.
        mode = draw(4)
        dwell = (3000, 5000, 8000, 12000)[draw(4)]
        fade = 250 * draw(4)
        keep = []
        for photo in album:
            favorite = draw(5) == 0
            aspect = draw(10)  # 0..2 portrait, 3..8 landscape, 9 panorama
            keep.append(mode == 0 or (mode == 1 and favorite)
                        or (mode == 2 and aspect >= 3) or (mode == 3 and aspect < 3))
            cost[photo] = dwell + fade + 2000 * favorite + 4000 * (aspect == 9)

        if not any(keep):
            keep = [True] * len(album)
        first = album[keep.index(True)]
        covers.append(first)
        # A preference change leaves the current photo visible until the
        # next advance. Find the next eligible photo even for excluded IDs.
        following = first
        for i in range(len(album) - 1, -1, -1):
            photo = album[i]
            nxt[photo] = following
            if keep[i]:
                selected.append(photo)
                following = photo

    queries = []
    minimum = horizon // 2
    for i in range(m):
        action = draw(10)
        if action < 3:
            start = covers[draw(len(covers))]
        elif action < 7:
            start = selected[draw(len(selected))]
        else:
            start = draw(n)
        # Exactly one duration draw per subsequent request at every horizon.
        count = horizon if i == 0 else minimum + draw(horizon - minimum + 1)
        queries.append((start, count))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    """Return the visible photo and elapsed milliseconds after each preview."""
    results = []
    for photo, advances in queries:
        elapsed = 0
        for _ in range(advances):
            elapsed += cost[photo]
            photo = nxt[photo]
        results.append((photo, elapsed))
    return tuple(results)
