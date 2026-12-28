"""Preview the final locations of warehouse routes as directed aisles change."""

from operator import itemgetter
from random import Random


def label():
    return ("Check pick routes during staged warehouse aisle maintenance",
            "Check inspection walks while testing closures at the dispatch gate")


def _layout(width, height):
    table = []
    for y in range(height):
        for x in range(width):
            place = y * width + x
            table.extend((place + 1 if x + 1 < width else place,
                          place + width if y + 1 < height else place,
                          place - 1 if x else place,
                          place - width if y else place))
    return tuple(table)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    width, height = 9, 8
    table = _layout(width, height)
    # Follow the cross aisle, turn down a rack aisle, then enter a side bay.
    picks = []
    for _ in range(48 + pick(9)):
        aisle = 1 + 2 * pick(4)
        depth = 1 + pick(height - 1)
        side = 2 * pick(2)
        picks.append(bytes(aisle) + bytes([1]) * depth + bytes([side]))

    doors = []
    for slot, target in enumerate(table):
        place, direction = divmod(slot, 4)
        y, x = divmod(place, width)
        if place != target and ((y == 0 and direction == 0) or
                                (x % 2 == 1 and direction == 1) or
                                (y > 0 and x % 2 == 1 and direction in (0, 2))):
            doors.append(slot)
    maintenance = []
    for _ in range(6):
        closed = sorted(doors, key=lambda _: draw())[:4]
        maintenance.extend((slot, slot // 4) for slot in closed)
        maintenance.extend((slot, table[slot]) for slot in reversed(closed))

    # Inspectors enter at the same gate and branch into different walks.
    walks = []
    for _ in range(40 + pick(9)):
        route = [0]
        place = table[0]
        for _ in range(9 + pick(5)):
            choices = [k for k in range(4) if table[4 * place + k] != place
                       and k != (route[-1] + 2) % 4]
            command = choices[pick(len(choices))]
            route.append(command)
            place = table[4 * place + command]
        walks.append(bytes(route))
    tests = []
    interior = [i for i, v in enumerate(table) if i // 4 and v != i // 4]
    for _ in range(12):
        slot = interior[pick(len(interior))]
        # Close the gate, block one segment, reopen the gate, restore the segment.
        tests.extend(((0, 0), (slot, slot // 4), (0, table[0]), (slot, table[slot])))

    return {"ordinary": ("keypad", table, tuple(picks), tuple(maintenance)),
            "adverse": ("keypad", table, tuple(walks), tuple(tests))}


def special(payload):
    """Evaluate distinct command prefixes in parent-before-child order."""
    _, initial, views, edits = payload
    table = list(initial)
    nodes = {}
    edges = []
    leaves = []
    for path in views:
        node = 0
        for key in path:
            pair = node, key
            child = nodes.get(pair)
            if child is None:
                edges.append(pair)
                child = nodes[pair] = len(edges)
            node = child
        leaves.append(node)
    del nodes
    project = itemgetter(*leaves) if len(leaves) > 1 else None
    used = [0] * len(table)

    def render(version):
        places = [0]
        for parent, key in edges:
            slot = 4 * places[parent] + key
            used[slot] = version
            places.append(table[slot])
        if project is not None:
            return project(places)
        return (places[leaves[0]],) if leaves else ()

    version = 1
    answer = render(version)
    history = [answer]
    for slot, value in edits:
        if table[slot] != value:
            table[slot] = value
            if used[slot] == version:
                version += 1
                answer = render(version)
        history.append(answer)
    return tuple(history)
