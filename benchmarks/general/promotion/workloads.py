"""Fresh ordered lookups in three synthetic applications. Python 3.10+."""

import operator
import random
import unicodedata


SEEDS = (9270049, 67034911)
SIZES = {"route": 384, "stock": 1024, "branch": 384}
REGIMES = ("reuse", "cold", "spike", "pair")
CAPS = ("full", "quarter")
TABLES = 8

_NAMES = ("Müller", "Marché du Parc", "Café de l’Été", "Käse & Brot",
          "São Miguel", "Köln Mitte", "Plaza del Río", "Bäckerei Nord")


def identity(x):
    return x


def canonical(title):
    return unicodedata.normalize("NFC", title.strip().casefold())


KEYS = {"route": identity, "stock": operator.itemgetter(1), "branch": canonical}


def _format(domain, code, pos):
    if domain == "route":
        return f"ST-{code}"
    if domain == "stock":
        # A shelf and positive quantity accompany each SKU.
        return pos, code, 1 + (17 * pos + code) % 90
    title = f"{_NAMES[code % len(_NAMES)]} #{code}"
    if pos % 3 == 0:
        return "  " + unicodedata.normalize("NFD", title) + "  "
    if pos % 3 == 1:
        return title.upper()
    return title


def cases():
    """Each setting appears with identical source snapshots under both caps."""
    names = [(d, r, s, c) for d in SIZES for r in REGIMES for s in SEEDS for c in CAPS]
    random.Random(915367).shuffle(names)
    return names


def generate(domain, regime, seed, cap):
    """Eight independent snapshots. Each caller gets rows and ready lookup keys."""
    n = SIZES[domain]
    k = n if cap == "full" else n // 4
    salt = 10 * tuple(SIZES).index(domain) + REGIMES.index(regime)
    rng = random.Random(101 * seed + salt)
    key = KEYS[domain]
    samples = []
    for _ in range(TABLES):
        known = rng.sample(range(1100000, 1800000), 7 * n // 8)
        absent = rng.sample(range(1800000, 1900000), 2)
        duplicates = set(rng.sample(range(n // 4, n), n // 8))
        ids = []
        source = iter(known)
        for pos in range(n):
            ids.append(rng.choice(ids) if pos in duplicates else next(source))
        if regime == "reuse":
            palette = rng.sample(known, 5) + absent[:1]
            queries = (palette * 6)[:32]
            rng.shuffle(queries)
        elif regime == "cold":
            queries = rng.sample(known, 32)
        elif regime == "spike":
            queries = rng.sample(known[:n // 8], 31) + absent[:1]
            rng.shuffle(queries)
        else:
            assert regime == "pair"
            queries = absent
        rows = tuple(_format(domain, code, pos) for pos, code in enumerate(ids))
        wants = tuple(key(_format(domain, code, -1)) for code in queries)
        samples.append((rows, wants, k))
    return tuple(samples)


def _fresh(text):
    return text.encode("utf-8").decode("utf-8")


def clone(domain, samples):
    """Rebuild strings and large integer keys without looking up any rows."""
    if domain == "stock":
        return tuple((tuple((bay, sku + 0, count) for bay, sku, count in rows),
                      tuple(code + 0 for code in wants), k)
                     for rows, wants, k in samples)
    return tuple((tuple(map(_fresh, rows)), tuple(map(_fresh, wants)), k)
                 for rows, wants, k in samples)
