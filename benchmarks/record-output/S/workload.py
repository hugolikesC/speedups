"""Generated configuration and validation snapshots. Construction is untimed."""
from random import Random


_REGIONS = ("bay", "delta", "hills", "lake", "meadow", "ridge", "shore", "vale")
_STREETS = (
    "ash", "birch", "cedar", "elm", "fir", "grove", "heath", "ivy",
    "juniper", "king", "lime", "maple", "oak", "park", "quay", "rose",
)


def _snapshot(bindings, versions, render):
    # A complete immutable description identifies a version across this stream.
    # Materialize fresh containers, including on rollback or an unchanged poll.
    table, values = {}, {}
    for name, spec in bindings.items():
        version = versions.setdefault(spec, len(versions))
        table[name] = version
        if version not in values:
            values[version] = render(*spec)
    return table, values


def _policy(locker, close, lead):
    return {
        "handoff": "locker" if locker else "counter",
        "slots": {"first": "06:00" if locker else "09:00", "last": close, "minutes": 30},
        "noticeMinutes": lead,
        "holdHours": 24 if locker else 48,
        "reminders": ["email", "sms"],
        "overflow": "counter" if locker else None,
    }


def _pickup(rng):
    regions = list(_REGIONS)
    rng.shuffle(regions)
    stores = {}
    for area, region in enumerate(regions):
        streets = list(_STREETS)
        rng.shuffle(streets)
        for i, street in enumerate(streets):
            stores[region + "-" + street] = area, i < 2, (area, i) == (1, 2)

    versions, frames = {}, []
    for day in range(24):  # Monday is day zero.
        default = "20:00" if 10 <= day < 16 else "19:00"
        bindings = {}
        for store, (area, locker, training_site) in stores.items():
            close = "16:00" if area == 0 and day % 7 >= 5 else default
            if locker:
                close = "22:00"
            elif training_site and day in (2, 3, 17, 18):
                close = "15:30"
            lead = (45, 60, 75, 90)[area % 4]
            if area == 2 and day in (7, 8):
                lead += 90
            bindings[store] = locker, close, lead
        frames.append(_snapshot(bindings, versions, _policy))
    return frames


_FEEDS = ("alder", "beech", "coral", "dune", "estuary",
          "flint", "glen", "harbor", "island", "jetty")
# Source column, unit, minimum, typical upper value, old limit, new limit.
# Minimum order size arrives in the files before the importer starts using it.
_FIELDS = (
    ("stock", "units", 0, 2500, 999999, 99999),
    ("case-pack", "units", 1, 48, 500, 144),
    ("dispatch", "days", 0, 14, 120, 45),
    ("weight", "g", 1, 7500, 50000, 30000),
    ("length", "mm", 1, 800, 2500, 1600),
    ("width", "mm", 1, 500, 1600, 1000),
    ("height", "mm", 1, 400, 1600, 1000),
    ("unit-price", "¢", 1, 25000, 2500000, 999999),
    ("minimum-order", "units", 1, 12, None, 100),
)


def _cell(rng, low, typical, old, new):
    draw = rng.randrange(1000)
    if draw < 8:
        return None
    if draw < 12:
        return low - 1
    if draw < 16:
        return (old or new) + 1
    if draw < 45 and old is not None:
        return rng.randint(new + 1, old)
    return rng.randint(low, typical)


def _summary(source, columns, revised):
    for field, unit, low, _, old, new in _FIELDS:
        limit = new if revised else old
        if limit is None:
            continue
        required = field != "minimum-order" and (revised or field != "dispatch")
        cells = columns[source, field]
        blank = outside = 0
        first = None
        for line, value in enumerate(cells, 2):  # Header occupies line one.
            if value is None:
                blank += 1
                if not required:
                    continue
            elif low <= value <= limit:
                continue
            else:
                outside += 1
            if first is None:
                first = line, value
        yield source + "-" + field, (
            field, unit, low, limit, required, len(cells), blank, outside, first
        )


def _report(field, unit, low, limit, required, rows, blank, outside, first):
    return {
        "column": field,
        "unit": unit,
        "integer": {"minimum": low, "maximum": limit, "required": required},
        "counts": {"rows": rows, "blank": blank, "outOfRange": outside},
        "firstRejection": None if first is None else {"line": first[0], "value": first[1]},
    }


def _catalog(rng):
    columns = {(feed, field[0]): [] for feed in _FEEDS for field in _FIELDS}
    versions, frames = {}, []
    for wave in range(1, 19):
        active = _FEEDS if wave == 1 else rng.sample(_FEEDS, 8)
        for feed in active:
            rows = rng.randint(12, 32)
            for field, _, low, typical, old, new in _FIELDS:
                cells = columns[feed, field]
                cells.extend(_cell(rng, low, typical, old, new) for _ in range(rows))

        # Preview stricter validation against the same input, revert, then adopt.
        profiles = (wave > 12,)
        if wave == 6:
            profiles = (False, True, False)
        elif wave == 12:
            profiles = (False, True)
        for revised in profiles:
            bindings = {}
            for feed in _FEEDS:
                bindings.update(_summary(feed, columns, revised))
            frames.append(_snapshot(bindings, versions, _report))
    return frames


def cases(seed: int) -> dict[str, list[tuple[dict[str, int], dict[int, object]]]]:
    """Return two independent streams. Version IDs are local to one stream."""
    return {
        "pickup-policy-defaults": _pickup(Random(seed)),
        "catalog-validation-upgrade": _catalog(Random(seed ^ 0xCA7A)),
    }
