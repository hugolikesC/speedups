"""How often does a document viewer find the requested page in its three most recent pages?"""


def initial(seed):
    return seed + 1, 97 + seed % 91, seed % 97, -1, -1, -1, 0, 0


def step(stream, pages, page, first, second, third, hits, loads):
    stream = stream * 16807 % 2147483647
    move = stream % 20
    if move == 0:
        page = stream // 20 % pages
    elif move < 7:
        page = (page - 1) % pages
    elif move < 18:
        page = (page + 1) % pages
    if page == first:
        hits += 1
    else:
        if page == second:
            hits += 1
        else:
            if page == third:
                hits += 1
            else:
                loads += 1
            third = second
        second = first
        first = page
    return stream, pages, page, first, second, third, hits, loads


def control(state, ticks):
    stream, pages, page, a, b, c, hits, loads = state
    requests = hits + loads + ticks
    for _ in range(ticks):
        stream = 16807 * stream % 2147483647
        action = stream % 20
        if action == 0:
            page = stream // 20 % pages
        elif action < 18:
            page = (page + (1 if action >= 7 else -1)) % pages
        if page == a:
            continue
        if page == b:
            a, b = b, a
        else:
            if page != c:
                loads += 1
            a, b, c = page, a, b
    return stream, pages, page, a, b, c, requests - loads, loads
