"""Two multilingual interfaces that request only the current screen's text."""

from random import Random


def _pick(rng, size):
    return int(rng.random() * size)


# Slot 0 selects English, French or Canadian French. Each subsequent triple
# stores one phrase in that order. A blank override and a missing one differ.
def _phrase(q, read):
    start = 1 + 3 * q
    for offset in range(read(0), 0, -1):
        text = read(start + offset)
        if text is not None:
            return text
    return read(start)


_MENU = (
    ("Filter coffee", "Café filtre", None), ("Latte", "Café latte", None),
    ("Mocha", "Moka", None), ("Cappuccino", "Cappuccino", None),
    ("Cold brew", "Café infusé à froid", None), ("Flat white", None, None),
    ("Iced coffee", "Café glacé", None), ("Americano", "Allongé", "Americano"),
    ("Green tea", "Thé vert", None), ("Black tea", "Thé noir", None),
    ("Mint tea", "Thé à la menthe", None), ("Earl Grey", None, None),
    ("Chai latte", "Chaï latte", None), ("Matcha", "Matcha", None),
    ("Chamomile", "Camomille", None), ("Iced tea", "Thé glacé", None),
    ("Lemonade", "Citronnade", "Limonade"), ("Apple juice", "Jus de pomme", None),
    ("Orange juice", "Jus d’orange", None), ("Milk", "Lait", None),
    ("Cocoa", "Chocolat chaud", None), ("Sparkling water", "Eau gazeuse", None),
    ("Peach smoothie", "Smoothie pêche", None), ("Soda", "Soda", "Boisson gazeuse"),
    ("Small", "Petit", None), ("Medium", "Moyen", None), ("Large", "Grand", None),
    ("Sold out", "Épuisé", "Rupture de stock"), ("Add", "Ajouter", None),
    ("Few left", "Stock limité", ""),
)
_SMALL, _SOLD, _ADD, _LOW = 24, 27, 28, 29
_EXTRA = 1 + 3 * len(_MENU)       # three surcharges, then (price, stock) per drink
_DRINK = _EXTRA + 3
_MONEY = len(_MENU)               # format, 24 stock bands, then four fields per variant
_VARIANT = _MONEY + 1 + 24


def _menu_text(q, read, ask):
    if q < _MONEY:
        return _phrase(q, read)
    if q == _MONEY:
        return "%d,%02d\u00a0$" if read(0) else "$%d.%02d"
    if q < _VARIANT:
        left = read(_DRINK + 2 * (q - _MONEY - 1) + 1)
        return 0 if left == 0 else (1 if left < 4 else 2)

    variant, field = divmod(q - _VARIANT, 4)
    drink, size = divmod(variant, 3)
    if field == 0:
        return ask(drink) + " · " + ask(_SMALL + size)
    if field == 1:
        cents = read(_DRINK + 2 * drink) + read(_EXTRA + size)
        return ask(_MONEY) % divmod(cents, 100)
    band = ask(_MONEY + 1 + drink)
    if field == 2:
        return ask(_SOLD) if band == 0 else ask(_ADD) + " · " + ask(q - 1)
    label = ask(q - 3) + ". " + ask(q - 1)
    note = ask(_LOW) if band == 1 else None
    return label + ". " + note if note else label


def _menu(rng):
    state = [2] + [s for row in _MENU for s in row] + [0, 65, 120]
    for drink in range(24):
        state.extend((225 + 25 * _pick(rng, 15), 2 if not drink else _pick(rng, 13)))
    initial = tuple(state)
    # Change the price while sold out. Then publish a regional translation
    # equal to the fallback, edit the fallback off screen and retire the override.
    french = 1 + 3 * _SMALL + 1
    opening = ({}, {_DRINK + 1: 0}, {_DRINK: state[_DRINK] + 25}, {_DRINK + 1: 12},
               {french + 1: "Petit"}, {french: "Format S"}, {french + 1: None},
               {french: "Petit"})
    frames = []
    for tick in range(120):
        page = (0, 1, 2, 0, 1, 0, 2, 1, 2, 0)[tick // 12]
        edits = {}
        if tick < len(opening):
            edits = opening[tick]
        elif tick % 4:
            pos = _DRINK + 2 * (page * 8 + _pick(rng, 8)) + 1
            edits[pos] = state[pos] - 1 if state[pos] else 8 + _pick(rng, 8)
        if tick in (36, 72, 96):
            edits[0] = {36: 0, 72: 1, 96: 2}[tick]
        for key, value in edits.items():
            state[key] = value

        # Title, button and accessible label for 24 variants plus a pinned item.
        start = _VARIANT + page * 24 * 4
        requests = tuple(start + 4 * v + f for v in range(24) for f in (0, 2, 3))
        selected = start + 4 * _pick(rng, 24)
        demand = () if tick in (5, 71) else requests + (selected, selected + 2)
        frames.append((edits, demand))
    return initial, _VARIANT + 72 * 4, _menu_text, frames


_RAIL = (
    ("Airport", "Aéroport", None), ("City Hall", "Hôtel de ville", None),
    ("West End", "Quartier ouest", None), ("University", "Université", None),
    ("Waterfront", "Front de mer", "Bord de l’eau"), ("Stadium", "Stade", None),
    ("Old Port", "Vieux-Port", None), ("Hillcrest", None, None),
    ("East Market", "Marché de l’est", None), ("Central", "Gare centrale", None),
    ("Garden Park", "Parc des jardins", None), ("North Quay", "Quai nord", None),
    ("Museum", "Musée", None), ("Lakeside", None, None),
    ("Tech Park", "Parc technologique", None), ("Hospital", "Hôpital", None),
    ("Track", "Voie", "Quai"), ("To be assigned", "À confirmer", None),
    ("On time", "À l’heure", None), ("Expected", "Prévu à", "Départ prévu à"),
    ("Cancelled", "Annulé", None),
)
_TRACK, _PENDING, _ON_TIME, _EXPECTED, _CANCELLED = 16, 17, 18, 19, 20
_TRAIN = 1 + 3 * len(_RAIL)       # destination, scheduled minute, track, delay
_CLOCK = len(_RAIL)               # clock convention, 12 tracks, then four fields per train
_ROW = _CLOCK + 1 + 12


def _time(minutes, style):
    hour, minute = divmod(minutes % 1440, 60)
    if style == "12h":
        return f"{hour % 12 or 12}:{minute:02d} {'AM' if hour < 12 else 'PM'}"
    return f"{hour:02d}{style}{minute:02d}"


def _rail_text(q, read, ask):
    if q < _CLOCK:
        return _phrase(q, read)
    if q == _CLOCK:
        return ("12h", ":", " h ")[read(0)]
    if q < _ROW:
        return f"{ask(_TRACK)} {q - _CLOCK}"

    train, field = divmod(q - _ROW, 4)
    pos = _TRAIN + train * 4
    if field == 0:
        return _time(read(pos + 1), ask(_CLOCK)) + " · " + ask(read(pos))
    if field == 3:
        parts = ask(q - 3), ask(q - 2), ask(q - 1)
        return ". ".join(text for text in parts if text is not None)
    delay = read(pos + 3)
    if delay < 0:
        return None if field == 1 else ask(_CANCELLED)
    if field == 1:
        track = read(pos + 2)
        return ask(_CLOCK + track) if track else ask(_PENDING)
    if not delay:
        return ask(_ON_TIME)
    return ask(_EXPECTED) + " " + _time(read(pos + 1) + delay, ask(_CLOCK))


def _rail(rng):
    state = [2] + [s for row in _RAIL for s in row]
    delays = (-1, 0, 0, 0, 0, 5, 10, 20, 30)
    state.extend((0, 330, 2, -1))
    for train in range(1, 96):
        state.extend((_pick(rng, 16), 330 + 11 * train, _pick(rng, 13),
                      delays[_pick(rng, len(delays))]))
    frames = []
    for batch in range(36):
        # Preview the same panel in all three locales before moving on.
        panel = batch % 3
        start = _ROW + panel * 32 * 4
        cells = tuple(start + 4 * i + col for col in range(4) for i in range(32))
        ticker = start + 4 * _pick(rng, 32)
        edits = {}
        if batch:
            pos = _TRAIN + 4 * (1 + _pick(rng, 95))
            edits[pos + 3] = delays[_pick(rng, len(delays))]
            edits[pos + 2] = _pick(rng, 13)
        if batch == 1:
            edits[_TRAIN + 2] = 9   # reassign a cancelled train on a hidden panel
        if batch == 3:
            edits[_TRAIN + 3] = 5   # reinstate it on the next visit
        for language in range(3):
            patch = edits.copy() if language == 0 else {}
            patch[0] = language
            frames.append((patch, cells + (ticker, ticker + 2)))
    return tuple(state), _ROW + 96 * 4, _rail_text, frames


def cases(seed: int):
    rng = Random(seed)
    return {"cafe-menu": _menu(rng), "rail-preview": _rail(rng)}
