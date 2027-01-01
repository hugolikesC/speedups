"""Fixed-size excerpts from Markdown notes for community venue events.

Search for complete level-two headings. Include a recurring introduction
and the first room task alongside other plausible searches. Reserve some
queries for rooms outside the booking list to guarantee misses.
"""

from random import Random


ROOMS = (
    "Hall", "Gallery", "Studio", "Foyer", "Cafe", "Lobby", "Atrium",
    "Annex", "Lounge", "Classroom", "Courtyard", "Pavilion", "Workshop",
    "Library", "Terrace", "Theatre", "Ballroom", "Garden", "Balcony",
    "Patio", "Loft", "Gym", "Auditorium", "Basement", "Chapel", "Cabin",
)
TASKS = (
    ("lighting", "Try the lamps with the display boards in place."),
    ("seating", "Leave a gap between the rows for the aisle."),
    ("signs", "Put the direction arrows up before doors open."),
    ("layout", "Mark the table positions on the floor plan."),
    ("sound", "Check the speakers from the far side of the space."),
    ("supplies", "Restock the boxes of tape, markers and clips."),
    ("access", "Keep the entrance clear during unloading."),
    ("storage", "Set aside a place for the empty packing cases."),
    ("cleaning", "Arrange a sweep after the last group leaves."),
    ("power", "Mark the outlets needed for the equipment."),
    ("setup", "Bring the folding tables in before the chairs."),
    ("teardown", "Return the borrowed stands to the store."),
    ("decor", "Match the banner colours to the event poster."),
)
EVENTS = ("Book fair", "Art show", "Craft market", "Open day", "Spring festival")
INTRO = ("Overview", "Plan", "Rooms", "Schedule", "Brief", "Summary", "Walkthrough")


def heading(title):
    return f"## {title}\n".encode("ascii")


def generate(seed, count, length, terms):
    rng = Random(seed)
    room_count = (terms + len(TASKS) - 1) // len(TASKS) + 2
    rooms = list(ROOMS)
    rooms.extend(f"Room {i + 1}" for i in range(room_count - len(ROOMS)))
    rng.shuffle(rooms)
    split = 3 * len(rooms) // 4
    booked, unused = rooms[:split], rooms[split:]
    introductions = rng.sample(INTRO, 2)
    files = []
    for index in range(count):
        spaces = rng.sample(booked, 5)
        note = bytearray(f"# {rng.choice(EVENTS)} {index + 1}\n\n", "ascii")
        note += heading(introductions[index % 2])
        note += ("\nThe booking covers " + ", ".join(spaces) + ".\n\n").encode("ascii")
        sections = [(space, label, task) for space in spaces for label, task in TASKS]
        rng.shuffle(sections)
        if index == 0:
            first_task = sections[0][:2]
        # Each task takes at least 64 bytes. Longer notes can cycle
        # through the checklist for another round of preparations.
        for j in range(length // 64 + 1):
            if len(note) >= length:
                break
            space, label, task = sections[j % len(sections)]
            note += heading(f"{space} {label}")
            minutes = rng.randrange(5, 45, 5)
            note += f"\n- [ ] {task}\n- Allow {minutes} minutes.\n\n".encode("ascii")
        files.append(bytes(note[:length]))

    missing = max(2, terms // 4)
    words = [heading(" ".join(first_task))]
    words.extend(heading(title) for title in introductions[:terms - missing - 1])
    remaining = terms - missing - len(words)
    for group, amount in ((unused, missing), (booked, remaining)):
        names = [
            f"{room} {label}" for room in group for label, _ in TASKS
            if (room, label) != first_task
        ]
        words.extend(heading(name) for name in rng.sample(names, amount))
    rng.shuffle(words)
    return tuple(files), tuple(words)
