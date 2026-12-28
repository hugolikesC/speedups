"""Estimate closed-stack library retrieval times for runs of request tickets."""

from random import Random


def label():
    return ("Compare cart sizes across a library's daily retrieval queue",
            "Retrieve scattered rush tickets individually from a weekly queue")


def _layout(draw):
    # Six aisles, eight shelf sections each, cross aisles at y=0 and y=18.
    # Section zero is the dispatch desk on the near cross aisle.
    locations = [(10, 0)]
    handling = [0]
    for aisle in range(6):
        for section in range(8):
            locations.append((4 * aisle, 2 * (section + 1)))
            handling.append(4 + int(6 * draw()))

    costs = []
    for x, y in locations:
        row = [0]
        for j in range(1, len(locations)):
            u, v = locations[j]
            if x == u:
                walk = abs(y - v)
            else:
                walk = abs(x - u) + min(y + v, 36 - y - v)
            row.append(walk + handling[j])
        costs.append(bytes(row))
    return tuple(costs)


def _tickets(draw, count):
    # Books on the same ticket often come from the same subject aisle.
    sizes = (1, 1, 1, 2, 2, 2, 3, 3, 4, 5)
    route = bytearray()
    ends = [0]
    for _ in range(count):
        subject = int(6 * draw())
        size = sizes[int(len(sizes) * draw())]
        for j in range(size):
            aisle = subject if j == 0 or draw() < 0.5 else int(6 * draw())
            route.append(1 + 8 * aisle + int(8 * draw()))
        ends.append(len(route))
    return bytes(route), ends


def cases(seed):
    draw = Random(seed).random
    config = _layout(draw)
    day, ends = _tickets(draw, 330 + int(90 * draw()))
    runs = []
    # Pack successive whole tickets without reordering the queue.
    for capacity in (30, 45, 60):
        start = 0
        for i in range(1, len(ends)):
            if ends[i] - start > capacity:
                runs.append((capacity, start, ends[i - 1]))
                start = ends[i - 1]
        runs.append((capacity, start, len(day)))

    n = 1650 + int(450 * draw())
    week, ends = _tickets(draw, n)
    urgent = []
    for _ in range(35 + int(18 * draw())):
        ticket = int(n * draw())
        urgent.append((ticket, ends[ticket], ends[ticket + 1]))
    return {"ordinary": ("width", day, config, tuple(runs)),
            "adverse": ("width", week, config, tuple(urgent))}


def special(payload):
    """Sum travel and handling costs, restarting at the desk for every run."""
    kind, route, costs, requests = payload
    if kind != "width":
        raise ValueError(kind)

    left, right, work = len(route), 0, 0
    for _, a, b in requests:
        if b > a:
            work += b - a
            if a < left:
                left = a
            if b > right:
                right = b
    answers = []
    if not work or work <= right - left:
        for token, a, b in requests:
            total = prev = 0
            for shelf in route[a:b]:
                total += costs[prev][shelf]
                prev = shelf
            answers.append((token, total))
    else:
        # prefix[i] includes the cost of retrieving the i-th book in the span.
        prefix = [0]
        total = prev = 0
        for shelf in route[left:right]:
            total += costs[prev][shelf]
            prefix.append(total)
            prev = shelf
        desk = costs[0]
        for token, a, b in requests:
            # Remove the first incoming edge as well as the preceding books.
            total = prefix[b - left] - prefix[a + 1 - left] + desk[route[a]] if b > a else 0
            answers.append((token, total))
    return tuple(answers)
