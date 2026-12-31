"""Project the next display case and accumulated lighting schedule drift."""


def generate(seed, n, m, horizon):
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(limit):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & mask
        return (state * limit) >> 64

    seconds = (15, 18, 20, 24, 27, 30, 30, 30, 32, 36, 40, 45)
    cost = [seconds[draw(len(seconds))] - 30 for _ in range(n)]
    nxt = [0] * n
    bookmarks = []
    first = 0
    while first < n:
        # Case numbers alternate across an aisle. Tour one side outward,
        # then the other side back to the entrance.
        end = first + 18 + draw(57)
        if end + 10 > n:
            end = n
        order = list(range(first, end, 2))
        order.extend(reversed(range(first + 1, end, 2)))
        bookmarks.append(first)
        cost[first] = 20 + draw(11)  # 50 to 60 seconds for the introduction

        # Consecutive optional cases lead into the next standard stop.
        # Override only public stops so their arrows bypass these sections.
        for src, dst in zip(order, order[1:] + [first]):
            nxt[src] = dst
        public = []
        i = 0
        while i < len(order):
            stop = min(len(order), i + 4 + draw(9))
            public.extend(order[i:stop])
            if stop == len(order):
                break
            bookmarks.append(order[stop])
            i = stop + 1 + draw(5)
        for src, dst in zip(public, public[1:] + [first]):
            nxt[src] = dst
        first = end

    # Cue starts are selected before any lengths are drawn.
    starts = [bookmarks[draw(len(bookmarks))] if draw(3) == 0 else draw(n)
              for _ in range(m)]
    low = horizon // 2
    queries = tuple((start, horizon if q == 0 else low + draw(horizon - low + 1))
                    for q, start in enumerate(starts))
    return tuple(nxt), tuple(cost), queries


def direct(nxt, cost, queries):
    results = []
    for case, count in queries:
        drift = 0
        for _ in range(count):
            drift += cost[case]
            case = nxt[case]
        results.append((case, drift))
    return tuple(results)
