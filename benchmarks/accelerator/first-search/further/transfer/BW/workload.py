"""Fictional cinema listings cropped to fixed-size pages for a festival guide.

Editors look for films on the current circuit, venues and screening details.
Their watch list also includes titles from a past programme absent this year.
"""

from random import Random


_TINTS = (
    "Copper", "Amber", "Violet", "Scarlet", "Indigo", "Silver", "Apricot", "Golden",
    "Ivory", "Crimson", "Azure", "Pearl", "Coral", "Saffron", "Lilac", "Jade",
)
_ICONS = (
    "Orchard", "Kite", "Mirror", "Compass", "Gate", "Ferry", "Lantern", "Drum",
    "Comet", "Glacier", "Piano", "River", "Crown", "Bell", "Grove", "Harbour",
)
_PLACES = (
    "Wispfen", "Orsilune", "Brasswake", "Finthorn", "Veskora", "Quillmere",
    "Lenswick", "Flutebay", "Orrivar", "Brumecroft", "Crayloom", "Frostleap",
    "Rainwharf", "Nuvrail", "Hushfold", "Veilmoor",
)
_VENUES = (
    "Nacre Quay Cinema", "Cinderwell Arcade", "Vellmark Picture Hall",
    "Frostbell Pavilion", "Corvid Spire Theatre", "Duskplume Screens",
    "Fableforge Auditorium", "Glowrush Playhouse",
)
_LANGUAGES = ("Orvic", "Kestran", "Vellin", "Pellish", "Nolori", "Marnic")
_FORMATS = ("Mica 3D", "Iris 48", "Roseprint", "Halo Reel", "Prismspan Wide")


def _title(code, rng):
    pair, place = divmod(code, len(_PLACES))
    tint, icon = divmod(pair, len(_ICONS))
    name = f"{_TINTS[tint]} {_ICONS[icon]}"
    town = _PLACES[place]
    return rng.choice((f"{name} at {town}", f"The {name} of {town}",
                       f"{town} and the {name}", f"{name} over {town}"))


def generate(seed, count, length, terms):
    rng = Random(seed)
    retired = max(2, terms // 4)
    pool = len(_TINTS) * len(_ICONS) * len(_PLACES)
    titles = [_title(i, rng) for i in rng.sample(range(pool), terms + retired)]
    current = titles[retired:]
    venues = rng.sample(_VENUES, len(_VENUES))
    details = dict.fromkeys(venues)
    films = []
    for title in current:
        minutes = rng.randint(71, 154)
        language, form = rng.choice(_LANGUAGES), rng.choice(_FORMATS)
        runtime = f"Running time {minutes} min"
        version = f"Language {language} | Format {form}"
        details.update(dict.fromkeys((runtime, language, form, version)))
        films.append((title, minutes, f"{runtime} | {version}"))

    files = []
    cursor = 0
    for i in range(count):
        edition, hall = divmod(i, len(venues))
        venue = venues[hall]
        page = bytearray(f"Emberkite Festival | Edition {edition + 1} | {venue}\n", "ascii")
        day, start = 1, rng.randrange(570, 661, 15)
        for _ in range(length // 64 + 1):  # Every screening card exceeds 64 bytes.
            title, minutes, info = films[cursor]
            clock = f"{start // 60:02d}:{start % 60:02d}"
            card = f"\n{title}\n{venue} | Day {day} | {clock}\n{info}\n"
            page.extend(card.encode("ascii"))
            if len(page) >= length:
                break
            cursor += 1
            if cursor == len(films):
                rng.shuffle(films)
                cursor = 0
            start += minutes + 15
            if start > 21 * 60:
                day, start = day + 1, 600
        files.append(bytes(page[:length]))

    labels = rng.sample(list(details), min(terms // 4, len(details)))
    queries = titles[:retired] + labels + rng.sample(current, terms - retired - len(labels))
    rng.shuffle(queries)
    return tuple(files), tuple(q.encode("ascii") for q in queries)
