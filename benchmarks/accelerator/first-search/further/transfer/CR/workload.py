"""Check a room directory against floor plans for an office campus.

Each plan lists four wings in walking order. Room labels share a wing
and room type prefix, then identify the building, level and door. Most
queries use current labels. The rest use an earlier room type at the
same address, as happens when a space is refitted and its sign changes.
"""

from random import Random


WINGS = ("North", "East", "South", "West")
ROOMS = (
    ("Meeting Room", 8, "display"),
    ("Meeting Suite", 16, "video wall"),
    ("Focus Room", 2, "writing desk"),
    ("Project Room", 6, "whiteboard"),
    ("Team Studio", 12, "workbenches"),
    ("Phone Booth", 1, "acoustic lining"),
)


def _label(wing, kind, address):
    return f"{wing} Wing / {kind} {address}".encode("ascii")


def generate(seed, count, length, terms):
    rng = Random(seed)
    files = []
    rooms = []
    for index in range(count):
        building, level = divmod(index, 16)
        floor = f"B{building + 1:02d}-{level + 1:02d}"
        header = f"Floor plan {floor}\nRoom | Side | Seats | Fittings\n".encode("ascii")
        sections = [[] for _ in WINGS]
        remaining = length - len(header)
        # Allocate pairs across wings evenly, then list each corridor in order.
        for position in range(length):
            pair, side = divmod(position, 2)
            bay, wing_index = divmod(pair, len(WINGS))
            wing = WINGS[wing_index]
            address = f"{floor}-{wing[0]}{2 * bay + side + 1:03d}"
            kind = rng.randrange(len(ROOMS))
            name, seats, fittings = ROOMS[kind]
            label = _label(wing, name, address)
            wall = "interior" if side else "window"
            row = label + f" | {wall} | {seats} | {fittings}\n".encode("ascii")
            if len(row) > remaining:
                break
            sections[wing_index].append(row)
            remaining -= len(row)
            rooms.append((label, wing, kind, address))
        plan = header + b"".join(row for section in sections for row in section)
        files.append(plan.ljust(length))

    # Draw distinct locations. Changing the type leaves the location fixed.
    words = []
    outdated = max(2, terms // 3)
    for i, (label, wing, kind, address) in enumerate(rng.sample(rooms, terms)):
        if i < outdated:
            old = (kind + rng.randrange(1, len(ROOMS))) % len(ROOMS)
            label = _label(wing, ROOMS[old][0], address)
        words.append(label)
    rng.shuffle(words)
    return tuple(files), tuple(words)
