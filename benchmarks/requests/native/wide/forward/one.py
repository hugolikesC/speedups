"""Preview localized cards in a stationery catalogue."""

from random import Random

ITEMS = 192
# English, UK, Australia, German, Austria, French, Canada, Spanish, Mexico.
PARENT = (-1, 0, 1, 0, 3, 0, 5, 0, 7)
LANGUAGE = (0, 0, 0, 1, 1, 2, 2, 3, 3)
NAMES = (
    ("Sketchbook", "Notebook", "Journal", "Planner"),
    ("Skizzenbuch", "Notizbuch", "Tagebuch", "Kalender"),
    ("Carnet de croquis", "Carnet de notes", "Journal", "Agenda"),
    ("Cuaderno de dibujo", "Libreta", "Diario", "Agenda"),
)
PAGES = ("pages", "Seiten", "pages", "páginas")
SLOTS = ITEMS * len(PARENT)
COUNT = 3 * SLOTS


def _compute(q, read, ask):
    if q < 2 * SLOTS:
        value = read(q)
        if value is None:
            edition = (q % SLOTS) // ITEMS
            parent = PARENT[edition]
            if parent >= 0:
                return ask(q - (edition - parent) * ITEMS)
        return value
    style = read(q)
    if style == 0:
        return None
    title = ask(q - 2 * SLOTS)
    if not title or style == 1:
        return title or None
    detail = ask(q - SLOTS)
    return title + " · " + detail if detail else title


def _entry(rng, i):
    field, slot = divmod(i, SLOTS)
    edition, item = divmod(slot, ITEMS)
    if field == 2:
        return rng.choice((0, 1, 1, 2, 2, 2, 2))
    if edition:
        # Regional overrides are sparser than first translations.
        if rng.randrange(10) < (3 if PARENT[edition] == 0 and edition != 1 else 8):
            return None
    language = LANGUAGE[edition]
    if field == 0:
        name = NAMES[language][item % 4]
        size = ("A4", "A5", "A6", "B5")[(item // 4) % 4]
        if rng.randrange(2):
            return f"{name} {size} / {item + 1:03d}"
        return f"{name} ({size}) – {item + 1:03d}"
    if rng.randrange(12) == 0:
        return ""  # Intentionally suppress an inherited detail.
    pages = (64, 96, 128, 192)[(item // 16) % 4]
    weight = (80, 90, 100)[item // 64]
    separator = rng.choice((", ", " / ", " • "))
    return f"{pages} {PAGES[language]}{separator}{weight} g/m²"


def cases(seed):
    rng = Random(seed)
    initial = tuple(_entry(rng, i) for i in range(COUNT))
    frames = []
    review = (2, 2, 4, 6, 8, 6, 4, 2)
    for t in range(96):
        edition = review[t // 12]
        page = 24 * (t // 48)
        edits = {}
        if t in (23, 47, 71):
            # Commit a language pack before opening the next preview.
            base = review[(t + 1) // 12] * ITEMS
            for field in (0, 1):
                for slot in range(base, base + ITEMS):
                    i = field * SLOTS + slot
                    edits[i] = _entry(rng, i)
            frames.append((edits, ()))
            continue
        for _ in range(rng.randrange(5)):
            item = rng.randrange(ITEMS) if rng.randrange(3) == 0 else page + rng.randrange(24)
            target = rng.choice((edition, edition, PARENT[edition], 0))
            i = rng.randrange(3) * SLOTS + target * ITEMS + item
            edits[i] = _entry(rng, i)
        start = edition * ITEMS + page
        cards = tuple(2 * SLOTS + start + j for j in range(24))
        details = tuple(start + rng.randrange(24) + field * SLOTS
                        for field in (0, 1) for _ in range(3))
        frames.append((edits, cards + details + cards[:2]))
    return {"catalog": (initial, COUNT, _compute, frames)}


_MISS = object()
_COLUMN = (_MISS,) * (COUNT // ITEMS)


def _text(values, q):
    while values[q] is None:
        edition = (q % SLOTS) // ITEMS
        parent = PARENT[edition]
        if parent < 0:
            break
        q -= (edition - parent) * ITEMS
    return values[q]


class _Preview:
    def __init__(self, initial):
        self.values = list(initial)
        self.clear()

    def clear(self):
        self.cache = [_MISS] * COUNT

    def apply(self, edits, requests):
        values = self.values
        if len(edits) >= ITEMS:
            self.clear()
            for i, value in edits.items():
                values[i] = value
        else:
            for i, value in edits.items():
                if values[i] != value:
                    values[i] = value
                    self.cache[i % ITEMS::ITEMS] = _COLUMN
        result = []
        cache = self.cache
        for q in requests:
            value = cache[q]
            if value is _MISS:
                if q < 2 * SLOTS:
                    value = _text(values, q)
                else:
                    mode = values[q]
                    value = (_text(values, q - 2 * SLOTS) or None) if mode else None
                    if value and mode == 2:
                        detail = _text(values, q - SLOTS)
                        if detail:
                            value += " · " + detail
                cache[q] = value
            result.append(value)
        return tuple(result)


def special(initial, count, compute):
    """Trusted catalogue implementation with per-item invalidation."""
    return _Preview(initial)
