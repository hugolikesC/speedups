"""Check which route values survive a name collision.
A loop can reuse its bound after range creation. Writing back to the origin
instead of the current stop quotes the same leg on every iteration.
"""

def local_rate(moves, origin, links, zones, rate):
    cost = 0
    stop = origin
    for step in range(moves):
        target = links[stop]
        if zones[target] == zones[stop]:
            cost += rate
        stop = target
    return cost

def reuse_bound(moves, origin, links, zones):
    cost = 0
    stop = origin
    for moves in range(moves):
        moves = links[stop]
        if zones[moves] != zones[stop]:
            cost += 3
        stop = moves
    return cost

def fixed_stop(moves, origin, links, zones, rate):
    cost = 0
    stop = origin
    for step in range(moves):
        target = links[stop]
        if zones[target] != zones[stop]:
            cost += rate
        origin = target
    return cost

def stop_as_rate(moves, origin, links, zones, rate):
    cost = 0
    rate = origin
    for step in range(moves):
        target = links[rate]
        if zones[target] != zones[rate]:
            cost += rate
        rate = target
    return cost

def origin_as_total(moves, origin, links, zones, rate):
    origin = 0
    stop = origin
    for step in range(moves):
        target = links[stop]
        if zones[target] != zones[stop]:
            origin += rate
        stop = target
    return origin

def adjusted_target(moves, origin, links, zones, rate):
    target = 0
    stop = origin
    for step in range(moves):
        target = links[stop]
        if zones[target] != zones[stop]:
            target += rate
        stop = target
    return target

def compare_ordinal(moves, origin, links, zones, rate):
    cost = 0
    stop = origin
    for step in range(moves):
        target = links[stop]
        if zones[target] != zones[step]:
            cost += rate
        stop = target
    return cost

def replace_table(moves, origin, links, zones, rate):
    cost = 0
    stop = origin
    for step in range(moves):
        links = links[stop]
        if zones[links] != zones[stop]:
            cost += rate
        stop = links
    return cost

def cases():
    return (
        (local_rate, (410, 0, [1, 2, 3, 1], [5, 6, 6, 9]), {"rate": -4}),
        (local_rate, (412, 2, [3, 0, 1, 3], [3, 2, 2, 2], 3), {}),
        (local_rate, (389, 1, [1, 0], ["A", "B"], None), {}),
        (local_rate, (1, -1, [1, 0], [2, 2], 1.5), {}),
        (reuse_bound, (421, 1, [1, 2, 3, 0], [0, 0, 1, 1]), {}),
        (reuse_bound, (0, 0, [0], [3]), {}),
        (reuse_bound, (4, 0, [1, 1], [1, 2]), {}),
        (fixed_stop, (403, 0, [1, 2, 2], [3, 4, 4], 7), {}),
        (fixed_stop, (389, 0, [1, 8], [3, 3], None), {}),
        (stop_as_rate, (397, 0, [2, 0, 1], [0, 1, 2], 8), {}),
        (stop_as_rate, (2, -1, [1, 0], [0, 1], None), {}),
        (origin_as_total, (413, 2, [1, 0, 2], [1, 2, 3], 2), {}),
        (origin_as_total, (3, None, [1, 1], [1, 2], 1.5), {}),
        (adjusted_target, (389, 0, [1, 1, 0], [0, 1, 0], 1), {}),
        (adjusted_target, (390, 0, [1, 1, 0], [0, 1, 0], 1), {}),
        (adjusted_target, (1, 0, [1, 1, 0], [0, 1, 0], 2), {}),
        (adjusted_target, (391, 0, [1, 1, 0], [0, 1, 0], 2), {}),
        (compare_ordinal, (400, 2, [2] * 400, [9, 1, 1, 9] * 100, -1), {}),
        (compare_ordinal, (401, 2, [2] * 400, [9, 1, 1, 9] * 100, -1), {}),
        (replace_table, (1, 1, [2, 0, 1], [2, 1, 4], 5), {}),
        (replace_table, (395, 1, [2, 0, 1], [2, 1, 4], 5), {}),
    )
