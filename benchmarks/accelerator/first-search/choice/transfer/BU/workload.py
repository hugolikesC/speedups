"""Core logs from an imaginary mineral collection.

A classification gives the series, mineral, colour and crystal habit.
A catalogue search includes whole mineral branches and named varieties.
Some queries describe a different habit for the same mineral and colour,
so the names share a long prefix even when only one variety was sampled.
"""

from random import Random


_SERIES = (
    "Avel", "Corvan", "Drelin", "Fenor", "Haskel", "Istral",
    "Lurim", "Neskar", "Orlun", "Quelar", "Tavon", "Zerith",
)
_ENDINGS = (
    "ite", "alite", "eline", "idine", "onite", "esite", "ovite", "arite",
    "olith", "ospar", "ulite", "esine", "acite", "enite", "orite", "inite",
)
_COLOURS = (
    "amber", "silver", "lilac", "rose", "green", "slate", "garnet",
    "honey", "smoke", "pearl", "azure", "copper", "indigo", "white",
)
_HABITS = ("bladed", "fibrous", "tabular", "prismatic", "granular", "needlelike")


def _core(rng, number, labels, length):
    log = bytearray(f"Core {number}\nDepth (cm) | Classification | Mass (g)\n", "ascii")
    # Record each variety, then let neighbouring samples share mineral bands.
    for i in range(length // 32 + 1):
        if i < len(labels):
            label = labels[i]
        elif rng.randrange(4) == 0:
            label = rng.choice(labels)
        log.extend(f"{i * 5:05d} | {label} | {rng.randint(2, 95)}\n".encode("ascii"))
        if len(log) >= length:
            break
    return bytes(log[:length])


def generate(seed, count, length, terms):
    rng = Random(seed)
    families = rng.sample(_SERIES, len(_SERIES))
    per_core = min(24, max(1, length // 128))
    cores_per_series = (count + len(families) - 1) // len(families)
    # Each mineral and colour pair belongs to one core in its series.
    choices = range(len(_ENDINGS) * len(_COLOURS))
    codes = [rng.sample(choices, cores_per_series * per_core) for _ in families]
    files, branches, varieties = [], [], []
    for i in range(count):
        group = i % len(families)
        family = families[group]
        labels = []
        for _ in range(per_core):
            kind, shade = divmod(codes[group].pop(), len(_COLOURS))
            branch = f"{family} series / {family.lower()}{_ENDINGS[kind]}"
            prefix = f"{branch} / {_COLOURS[shade]} "
            local, alternate = rng.sample(_HABITS, 2)
            labels.append(prefix + local)
            varieties.append((prefix + local, prefix + alternate))
            branches.append(branch)
        files.append(_core(rng, i + 1, labels, length))

    branches = list(dict.fromkeys(branches))
    queries = rng.sample(branches, min(len(branches), terms // 6))
    alternatives = max(2, terms // 3)
    selected = rng.sample(varieties, terms - len(queries) - alternatives)
    queries.extend(local for local, _ in selected)
    queries.extend(other for _, other in selected[:alternatives])
    rng.shuffle(queries)
    return tuple(files), tuple(query.encode("ascii") for query in queries)
