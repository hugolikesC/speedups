"""Invented proof pages for a bilingual programme and a plate index."""
from html import escape
from random import Random


def visit_label(request):
    """Render the room and time allowance of a printed activity listing."""
    lang, _, rest = request.partition("|")
    number, _, room = rest.partition("|")
    if lang not in ("en", "fr") or not room:
        return None
    if not (1 <= len(number) <= 3 and number.isascii() and number.isdecimal()):
        return None

    hours, minutes = divmod(int(number), 60)
    french = lang == "fr"
    parts = []
    if hours:
        unit = "heure" if french else "hour"
        parts.append(f"{hours} {unit}" + ("s" if hours != 1 else ""))
    if minutes:
        parts.append(f"{minutes} minute" + ("s" if minutes != 1 else ""))
    if parts:
        duration = (" et " if french else " and ").join(parts)
        note = ("Prévoyez " if french else "Allow ") + duration + "."
    else:
        note = "Venez à tout moment." if french else "Drop in at any time."
    return f'<p lang="{lang}"><b>{escape(room, quote=False)}</b><br/>{note}</p>'


def _programme(rng):
    rooms = (
        ("Print & Bind", "Impression & reliure"),
        ("Blue Gallery", "Galerie bleue"),
        ("Studio East", "Atelier est"),
        ("Map Room", "Salle des cartes"),
        ("Light & Colour", "Lumière & couleur"),
        ("North Hall", "Hall nord"),
        ("Paper Workshop", "Atelier du papier"),
    )
    lengths = (0, 15, 20, 30, 45, 60, 75, 90, 105, 120, 150)
    regular = [rng.sample(lengths, 4) for _ in rooms]
    batches = []
    for _ in range(6):
        for (english, french), options in zip(rooms, regular):
            # A weekly page for this room, including a visiting workshop.
            events = [rng.choice(options) for _ in range(rng.randrange(11, 19))]
            events.insert(rng.randrange(len(events) + 1), rng.randrange(5, 37) * 5)
            page = []
            for minutes in events:
                page.append(f"en|{minutes}|{english}")
                page.append(f"fr|{minutes}|{french}")
            batches.append(page)
    return batches


def end_column(line):
    """Column just past the last nonblank character in a tabbed ASCII line."""
    return len(line.rstrip(" \t").expandtabs(8))


def _index_edits(rng):
    subjects = ("Orchard in rain", "Evening tram", "Pier at dusk", "Cloud study",
                "Winter garden", "Night market", "Old bridge", "River bend")
    media = ("Pencil and wash", "Two-colour screen print", "Gouache on board",
             "Block print", "Layered paper", "Pastel on paper")
    views = ("Detail of the upper panel", "Full reproduction", "Preparatory sketch",
             "Colour separation", "Reverse of the original", "First impression")
    batches = []
    for sheet in range(32):
        pasted = ["Plate\tTitle\tTechnique\tView\tPage"]
        changed = []
        undo = []
        corrections = rng.sample(range(72), rng.randrange(10, 26))
        for row in range(72):
            plate = 72 * sheet + row + 1
            fields = (f"{plate:04d}", rng.choice(subjects), rng.choice(media), rng.choice(views))
            entry = "\t".join(fields)
            page = (plate + 2) // 3
            padding = rng.choice(("", "  ", "\t", " \t "))
            pasted.append(f"{entry}\tp. {page}{padding}")
            if row in corrections:
                changed.append(f"{entry}\tsee foldout {page}")
                undo.append(pasted[-1])
        batches.extend((pasted, changed))
        if rng.randrange(4) == 0:
            batches.append(undo)
    return batches


def cases(seed):
    rng = Random(seed)
    yield "l-visit-labels", visit_label, _programme(rng)
    yield "l-index-ruler", end_column, _index_edits(rng)
