"""Queries for independent kitchen quotes and pooled bottling orders."""

from random import Random


def _ceil(n, d):
    return (n + d - 1) // d


# Kitchen inputs. Lots have gross grams, usable parts per thousand and cents/kg.
# Each recipe has a portion target and batch yield, then four ingredient lines
# in a separate table of (preferred lot, usable grams per batch) pairs.
_LOTS = 48
_RECIPES = 32
_LINES = 4 * _RECIPES
_HEADERS = 3 * _LOTS
_ITEMS = _HEADERS + 2 * _RECIPES

# Question ranges start with usable grams per lot at zero.
_BATCHES = _LOTS
_NEED = _BATCHES + _RECIPES
_CHOICE = _NEED + _LINES
_COST = _CHOICE + _LINES
_QUOTE = _COST + _LINES
_STATUS = _QUOTE + _RECIPES


def _kitchen(q, read, ask):
    if q < _BATCHES:
        stock = read(3 * q)
        return 0 if stock is None else stock * read(3 * q + 1) // 1000
    if q < _NEED:
        i = _HEADERS + 2 * (q - _BATCHES)
        return _ceil(read(i), read(i + 1))
    if q < _CHOICE:
        line = q - _NEED
        return ask(_BATCHES + line // 4) * read(_ITEMS + 2 * line + 1)
    if q < _COST:
        line = q - _CHOICE
        grams = ask(_NEED + line)
        first = read(_ITEMS + 2 * line)
        if ask(first) >= grams:
            return first
        return first + 1 if ask(first + 1) >= grams else None
    if q < _QUOTE:
        line = q - _COST
        lot = ask(_CHOICE + line)
        if lot is None:
            return None
        gross = _ceil(1000 * ask(_NEED + line), read(3 * lot + 1))
        return _ceil(gross * read(3 * lot + 2), 1000)
    if q < _STATUS:
        total = 0
        start = _COST + 4 * (q - _QUOTE)
        for i in range(start, start + 4):
            cost = ask(i)
            if cost is None:
                return None
            total += cost
        return total
    status = "listed"
    start = _CHOICE + 4 * (q - _STATUS)
    for i in range(start, start + 4):
        lot = ask(i)
        if lot is None:
            return "blocked"
        if lot % 2:
            status = "substitute"
    return status


def _quotes(pick):
    initial = []
    for _ in range(_LOTS):
        initial.extend((1200 + pick(4200), 800 + pick(201), 180 + pick(1500)))
    for _ in range(_RECIPES):
        initial.extend((20 + pick(60), 12 + pick(13)))
    for recipe in range(_RECIPES):
        for group in range(4):
            # Different groups ensure a lot occurs at most once in any quote.
            family = 6 * group + (recipe if recipe < 6 else pick(6))
            initial.extend((2 * family, 150 + pick(700)))

    frames = []
    for tick in range(96):
        edits = {}
        if tick:
            edits[3 * pick(_LOTS)] = None if tick % 13 == 0 else 400 + pick(5000)
            if tick % 3 == 0:
                edits[3 * pick(_LOTS) + 2] = 180 + pick(1500)
            if tick % 4 == 0:
                edits[_HEADERS + 2 * pick(_RECIPES)] = 20 + pick(60)
            if tick % 11 == 0:
                edits[3 * pick(_LOTS) + 1] = 800 + pick(201)

        # A rotating menu page and one expanded ingredient card.
        page = [(8 * (tick // 6) + i) % _RECIPES for i in range(24)]
        focus = page[pick(len(page))]
        view = [_QUOTE + r for r in page] + [_STATUS + r for r in page]
        view.append(_BATCHES + focus)
        for line in range(4 * focus, 4 * focus + 4):
            view.extend((_NEED + line, _CHOICE + line, _COST + line))
        view.append(_QUOTE + focus)
        if tick % 12 == 0:
            view.extend(range(_LOTS))
        frames.append((edits, () if tick % 23 == 22 else tuple(view)))
    return tuple(initial), _STATUS + _RECIPES, _kitchen, frames


# Bottling inputs. Three package sizes per blend, four blends per family.
_ML = (250, 500, 1000)
_CASE = (24, 12, 6)
_BLENDS = 24
_SKUS = 3 * _BLENDS
_BASE = 12  # materials 0..11 are six pairs of approved concentrates
_MATERIALS = _BASE + 1
_MIX = 2 * _SKUS                 # after (orders, finished stock) per SKU
_BINS = _MIX + 5 * _BLENDS       # after (tank, yield, variant, dose A, dose B)

# Question ranges start with bottles to produce per SKU at zero.
_FILL = _SKUS
_RUN = _FILL + _BLENDS
_SOURCE = _RUN + _BLENDS
_DOSE = _SOURCE + _BLENDS
_DRAW = _DOSE + _BLENDS
_BUY = _DRAW + _MATERIALS
_LEFT = _BUY + _MATERIALS


def _bottling(q, read, ask):
    if q < _FILL:
        order = read(2 * q)
        if not order:
            return 0
        units = _CASE[q % 3]
        return units * _ceil(max(0, order - read(2 * q + 1)), units)
    if q < _RUN:
        start = 3 * (q - _FILL)
        return sum(ask(start + i) * ml for i, ml in enumerate(_ML))
    if q < _SOURCE:
        blend = q - _RUN
        fill = ask(_FILL + blend)
        if not fill:
            return 0
        i = _MIX + 5 * blend
        net = fill - read(i)
        return 0 if net <= 0 else _ceil(net, read(i + 1))
    if q < _DOSE:
        blend = q - _SOURCE
        if not ask(_RUN + blend):
            return None
        return 2 * (blend // 4) + read(_MIX + 5 * blend + 2)
    if q < _DRAW:
        blend = q - _DOSE
        source = ask(_SOURCE + blend)
        if source is None:
            return 0
        rate = read(_MIX + 5 * blend + 3 + source % 2)
        return rate * ask(_RUN + blend)
    if q < _BUY:
        material = q - _DRAW
        if material == _BASE:
            return sum(60000 * ask(_RUN + b) - ask(_DOSE + b) for b in range(_BLENDS))
        start = 4 * (material // 2)
        return sum(ask(_DOSE + b) for b in range(start, start + 4)
                   if ask(_SOURCE + b) == material)
    if q < _LEFT:
        material = q - _BUY
        gross = ask(_DRAW + material)
        if not gross:
            return 0
        i = _BINS + 2 * material
        net = gross - read(i)
        return 0 if net <= 0 else _ceil(net, read(i + 1))
    material = q - _LEFT
    i = _BINS + 2 * material
    packs = ask(_BUY + material)
    return read(i) + packs * read(i + 1) - ask(_DRAW + material)


def _orders(pick):
    initial = []
    for sku in range(_SKUS):
        initial.extend((pick(20 * _CASE[sku % 3]), pick(5 * _CASE[sku % 3])))
    for _ in range(_BLENDS):
        initial.extend((pick(80001), 51000 + pick(9001), pick(2),
                        5000 + pick(5001), 3000 + pick(4001)))
    for m in range(_MATERIALS):
        pack = 50000 if m == _BASE else 5000 * (1 + pick(3))
        initial.extend((pick(8 * pack), pack))

    frames = []
    for day in range(96):
        # Each plan uses a fresh forecast and finished-stock snapshot.
        edits = {}
        for sku in range(_SKUS):
            units = _CASE[sku % 3]
            paused = (sku // 3 + day) % 7 == 0
            edits[2 * sku] = 0 if paused else pick(20 * units)
            edits[2 * sku + 1] = pick(5 * units)
        for b in range(_BLENDS):
            i = _MIX + 5 * b
            edits[i] = pick(80001)
            if (b + day) % 4 == 0:
                edits[i + 1] = 51000 + pick(9001)
            if (b + day) % 5 == 0:
                edits[i + 2] = pick(2)
        for m in range(_MATERIALS):
            i = _BINS + 2 * m
            edits[i] = pick(8 * initial[i + 1])

        # Some reviews cover just one family. Most include pooled orders.
        start = 4 * (day % 6)
        view = list(range(3 * start, 3 * start + 12))
        for b in range(start, start + 4):
            view.extend((_RUN + b, _SOURCE + b, _DOSE + b))
        if day % 5:
            view.extend(range(_BUY, _BUY + _MATERIALS))
            if day % 2:
                view.extend(range(_LEFT, _LEFT + _MATERIALS))
        view.append(_RUN + start)
        frames.append((edits, () if day % 31 == 30 else tuple(view)))
    return tuple(initial), _LEFT + _MATERIALS, _bottling, frames


def cases(seed: int):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    return {"kitchen-quotes": _quotes(pick), "bottling-orders": _orders(pick)}
