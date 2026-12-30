"""A multilingual directory of display labels for aquarium tanks."""

import random


TITLE = "Aquarium tank labels by gallery and tank number"
DESCRIPTION = (
    "The aquarium directory shows up to 24 labels on its first page, "
    "ordered by gallery name and then tank number. Labels for the same "
    "tank keep their original publication order."
)


def make(n, seed):
    rng = random.Random(seed)
    galleries = (
        "Blue Grotto", "Coral Gardens", "Driftwood Bay", "Flooded Forest",
        "Glass Tunnel", "Kelp Hall", "Lagoon", "Open Ocean", "River Bend",
        "Rock Pools", "Shallows", "Sunlit Reef",
    )
    panels = ("Overview", "Viewing tips", "Habitat map", "Photo caption",
              "Audio guide", "Spotlight", "Quiz", "Look closer")
    languages = ("en", "es", "fr", "de", "ja")
    # Each gallery has 20 tanks. Translations arrive together for each panel.
    slots = len(galleries) * 20 * len(panels)
    batches = (n + len(languages) - 1) // len(languages)
    rows = []
    for slot in rng.sample(range(slots), batches):
        location, panel = divmod(slot, len(panels))
        gallery, tank = divmod(location, 20)
        for language in languages[:n - len(rows)]:
            asset = f"TL{len(rows) + 1:04d}"
            rows.append((asset, galleries[gallery], tank + 1, panels[panel], language))
    return tuple(rows)


def primary(row):
    return row[1]


def secondary(row):
    return row[2]


def limit(n):
    return min(n, 24)
