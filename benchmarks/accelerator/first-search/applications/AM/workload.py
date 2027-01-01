"""Excerpts from workshop schedules with named planning constraints.

Each class uses part of a shared checklist. Searches mix adopted constraints
with proposals omitted for that class, even when other classes use the same
rule. The opening two checks on the first schedule are always included.
"""

from random import Random


CLASSES = (
    "Bookbinding", "Weaving", "Block printing", "Wood carving", "Embroidery",
    "Paper folding", "Jewellery", "Drawing", "Mosaic", "Leatherwork",
    "Modelling", "Quilting", "Calligraphy", "Textile dyeing", "Watercolour",
    "Basketry", "Stencilling", "Paper making", "Pottery", "Screen printing",
)

RULES = (
    ("Minimum enrolment", 3, 6, "people"),
    ("Seat limit", 12, 24, "people"),
    ("Tutor cover", 1, 3, "tutors"),
    ("Setup allowance", 15, 40, "minutes"),
    ("Cleanup allowance", 10, 30, "minutes"),
    ("Maximum duration", 60, 150, "minutes"),
    ("Materials budget", 5, 25, "dollars per seat"),
    ("Storage limit", 2, 6, "bins"),
    ("Booking deadline", 2, 7, "days ahead"),
    ("Delivery window", 20, 50, "minutes"),
    ("Working space", 60, 100, "cm per seat"),
    ("Spare supplies", 2, 5, "kits"),
    ("Tool sharing limit", 2, 4, "people per set"),
    ("Room hire ceiling", 40, 80, "dollars per hour"),
    ("Waiting list limit", 4, 10, "people"),
    ("Order lead time", 8, 18, "days"),
)


def generate(seed, count, length, terms):
    rng = Random(seed)
    topics = list(CLASSES)
    rng.shuffle(topics)
    proposals = max(2, terms // 4)
    adopted = terms - proposals
    # Each class adopts eleven rules and leaves five under consideration.
    classes = max(12, (adopted + 10) // 11, (proposals + 4) // 5)
    plans, current, pending = [], [], []
    for i in range(classes):
        section = f"{topics[i % len(topics)]} {i + 1:02d}"
        labels = [(f"{section} / {rule}", lo, hi, unit) for rule, lo, hi, unit in RULES]
        rng.shuffle(labels)
        plans.append((section, labels[:11]))
        current.extend(label[0] for label in labels[:11])
        pending.extend(label[0] for label in labels[11:])

    searches = current[:2] + rng.sample(current[2:], adopted - 2)
    searches.extend(rng.sample(pending, proposals))
    rng.shuffle(searches)

    files = []
    for day in range(count):
        page = bytearray(f"Workshop schedule {day + 1:04d}\n".encode())
        # Six named constraints always contribute more than 100 bytes.
        for block in range(1 + length // 100):
            section, rules = plans[(day + block) % classes]
            page.extend(f"\nSession {block + 1} - {section}\n".encode())
            for name, lo, hi, unit in rules[:2] + rng.sample(rules[2:], 4):
                page.extend(f"- {name}: {rng.randint(lo, hi)} {unit}\n".encode())
            if len(page) >= length:
                break
        files.append(bytes(page[:length]))
    return tuple(files), tuple(name.encode() for name in searches)
