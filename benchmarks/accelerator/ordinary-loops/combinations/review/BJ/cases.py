"""Transfer fees follow adjacent zone labels, even across a circuit boundary.

Different stops can share a zone. A trip also needs the final destination's
label, although its outgoing link is needed only if the trip continues.
"""


def changes(n, start, links, zones, fee):
    cost = 0
    stop = start
    for i in range(n):
        destination = links[stop]
        if zones[destination] != zones[stop]:
            cost += fee
        stop = destination
    return cost


def same_zone(n, start, links, zones, fee):
    cost = 0
    stop = start
    for i in range(n):
        destination = links[stop]
        if zones[destination] == zones[stop]:
            cost += fee
        stop = destination
    return cost


def outside_origin(n, start, links, zones, fee):
    cost = 0
    stop = start
    for i in range(n):
        destination = links[stop]
        if zones[destination] != zones[start]:
            cost += fee
        stop = destination
    return cost


def different_stops(n, start, links, zones, fee):
    cost = 0
    stop = start
    for i in range(n):
        destination = links[stop]
        if destination != stop:
            cost += fee
        stop = destination
    return cost


def cases():
    # Two feeder legs, then a five-leg circuit. Leg 527 closes a lap
    # from zone 8 to zone 4. Both neighbouring legs stay within a zone.
    route = [3, 2, 4, 1, 5, 6, 1]
    zones = [1, 4, 4, 1, 4, 8, 8]
    rows = [
        (fn, (n, 0, route.copy(), zones.copy(), 7), {})
        for fn, n in ((changes, 526), (changes, 527), (changes, 528),
                      (same_zone, 527), (outside_origin, 527), (different_stops, 527))
    ]
    rows.extend([
        (changes, (643, 0, [0], [2]), {"fee": 9}),
        (same_zone, (643, 0, [0], [2], 9), {}),
        (changes, (513, 0, [1, 0], [6, 6], 11), {}),
        (changes, (0, -4, [], [], 3), {}),
        (changes, (1, 0, [1, 2, 0], [3, 5], 4), {}),
        (changes, (2, 0, [1, 2, 0], [3, 5], 4), {}),
        (changes, (612, -3, [-1, 0, -3], [12, 12, -4], -7), {}),
        (changes, (612, -1, [0, 1, 0], [5, 9], 6), {}),
        (changes, (1, -4, [1, 2, 0], [3, 5, 4], 4), {}),
        (changes, (507, 0, [1, 2, 0], [1, True, 1.0], None), {}),
    ])

    # Descend to stop zero. Only the next leg uses its bad link.
    for n, exit_stop in ((416, 417), (417, 417), (417, -418), (417, None)):
        links = [exit_stop] + list(range(416))
        labels = [i // 9 for i in range(417)]
        rows.append((changes, (n, 416, links, labels, 3), {}))

    # The final stop has a valid label but no outgoing link.
    for n in (413, 414):
        links = list(range(1, 414))
        labels = [0] * 413 + [1]
        rows.append((changes, (n, 0, links, labels, 15), {}))
    return rows
