"""Search synthetic garden catalogue pages for descriptions of flower visitors.

Queries include names, pairs and sightings from complete entries. Other
queries use pollinators omitted from this edition, with the same wording.
Each document is a fixed-size excerpt and can end partway through a listing.
"""

from random import Random


VISITORS = (
    "honey bees", "bumblebees", "hoverflies", "leafcutter bees",
    "mason bees", "mining bees", "carder bees", "carpenter bees",
    "sweat bees", "furrow bees", "bee flies", "pollen beetles",
    "flower chafers", "peacock butterflies", "red admirals", "painted ladies",
    "brimstones", "meadow browns", "small tortoiseshells", "common blues",
    "orange tips", "small skippers", "hawk moths", "silver Y moths",
)
FLOWERS = (
    "lavender", "catmint", "salvia", "borage", "thyme", "marjoram",
    "cornflowers", "cosmos", "hyssop", "yarrow", "vervain", "dahlias",
    "scabious", "coneflowers", "sunflowers", "asters", "foxgloves",
    "penstemon", "wild roses", "calendula",
)
SEASONS = ("late spring", "early summer", "June", "July", "late summer", "September")
BEDS = ("the courtyard", "the gravel garden", "the long border", "the meadow")
ACTIONS = ("on", "visiting", "around", "returning to")
NOTES = ("Look for", "Garden notes record", "Photos show", "Visitors include")


def generate(seed, count, length, terms):
    rng = Random(seed)
    visitors = rng.sample(VISITORS, len(VISITORS))
    featured, omitted = visitors[:16], visitors[16:]
    pages = []
    names = {}
    observed = {}
    for number in range(1, count + 1):
        bed = rng.choice(BEDS)
        page = bytearray(f"Plants for {bed} | catalogue page {number}\n\n", "ascii")
        # Every entry occupies more than 64 bytes.
        for _ in range(length // 64 + 1):
            plant = rng.choice(FLOWERS)
            first, second = rng.sample(featured, 2)
            pair = f"{first} and {second}"
            visit = f"{second} {rng.choice(ACTIONS)} {plant}"
            sighting = f"{visit} in {rng.choice(SEASONS)}"
            pack = rng.choice((3, 6, 9, 12))
            page.extend(f"{plant.title()} | pack of {pack} plants\n".encode("ascii"))
            page.extend(f"{rng.choice(NOTES)} {first} and {sighting}.\n\n".encode("ascii"))
            if len(page) > length:
                break
            names[first] = names[second] = None
            for phrase in (pair, visit, sighting):
                observed[phrase] = None
        pages.append(bytes(page[:length]))

    # Keep some short name searches even when long descriptions dominate.
    choices = rng.sample(list(names), min(len(names), max(2, terms // 12)))
    needed = 2 * terms // 3 - len(choices)
    choices.extend(rng.sample(list(observed), min(len(observed), needed)))
    choices.extend(omitted[:2])
    alternatives = []
    for visitor in omitted:
        alternatives.extend(f"{a} and {visitor}" for a in featured)
        for action in ACTIONS:
            for plant in FLOWERS:
                visit = f"{visitor} {action} {plant}"
                alternatives.extend((visit, f"{visit} in {rng.choice(SEASONS)}"))
    choices.extend(rng.sample(alternatives, terms - len(choices)))
    rng.shuffle(choices)
    return tuple(pages), tuple(phrase.encode("ascii") for phrase in choices)
