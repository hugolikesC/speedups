"""Cross-check architectural references in room schedules and text floor plans.

Each pair of sheets describes one wing on one level of an arts complex.
The search list mixes drawing titles, room numbers, finishes and exact
labels. It includes two proposed spaces and earlier dimensions from before
a partition moved by 300 mm. These references are absent from the issue.
"""

from random import Random


USES = ("Studio", "Gallery", "Store", "Workshop", "Lobby", "Reading room",
        "Rehearsal room", "Print room", "Archive", "Kitchenette", "Office")
FINISHES = ("Oak", "Terrazzo", "Cork", "Linoleum", "Tile", "Concrete")


def _line(text):
    return (text.ljust(63) + "\n").encode("ascii")


def generate(seed, count, length, terms):
    rng = Random(seed)
    files, rooms = [], []
    rows_per_sheet = (length + 63) // 64 - 2  # Two heading lines.
    for pair in range((count + 1) // 2):
        wing = "ABCDEFGH"[pair % 8]
        level = pair // 8 + 1
        zone = f"{wing}{level:02}"
        title = f"Wing {wing}    Level {level:02}    Revision {rng.randint(1, 9)}"
        schedule = bytearray(_line(f"ROOM SCHEDULE    RS-{zone}    {title}"))
        schedule.extend(_line("Room ID  Use               Area m2  Floor       Door   Wall"))
        plan = bytearray(_line(f"FLOOR PLAN       FP-{zone}    {title}"))
        plan.extend(_line("Grid references and internal dimensions in millimetres"))

        for number in range(1, rows_per_sheet + 1):
            room = f"{zone}-{number:03}"
            use, finish = rng.choice(USES), rng.choice(FINISHES)
            width = 600 * rng.randint(5, 16)
            depth = 600 * rng.randint(5, 18)
            hundredths = width * depth // 10000
            square_metres = f"{hundredths // 100}.{hundredths % 100:02}"
            door, wall = f"D-{rng.randint(1, 12):02}", f"PT-{rng.randint(1, 6):02}"
            grid = f"{chr(65 + (number - 1) % 16)}{(number - 1) // 16 + 1}"
            schedule.extend(_line(
                f"{room}  {use:<17} {square_metres:>7}  {finish:<10}  {door}   {wall}"
            ))
            note = f"Room {room} | {width} x {depth} mm"
            plan.extend(_line(f"Grid {grid:<3} | {note} | {door} | {wall}"))
            rooms.append((room, use, width, depth))

        files.append(bytes(schedule[:length]))
        if len(files) < count:
            files.append(bytes(plan[:length]))

    second_title = "FLOOR PLAN" if count > 1 else "Room ID"
    queries = ["ROOM SCHEDULE", second_title, "Roof terrace", "Sculpture court"]
    tags = USES + FINISHES
    queries.extend(rng.sample(tags, min(len(tags), terms // 8)))
    selection = rng.sample(rooms, min(len(rooms), terms - len(queries)))
    for i, (room, use, width, depth) in enumerate(selection):
        if i % 4 == 0:
            queries.append(room)
        elif i % 4 == 1:
            queries.append(f"{room}  {use}")
        else:
            if i % 4 == 3:
                width += 300
            queries.append(f"Room {room} | {width} x {depth} mm")
    # Small issues may run out of room numbers before the proposed annex.
    for number in range(1, terms - len(queries) + 1):
        queries.append(f"Annex room {number:03}")
    rng.shuffle(queries)
    return tuple(files), tuple(query.encode("ascii") for query in queries)
