"""Arrange an illustrated field guide to common rocks."""

from random import Random


TITLE = "Common rock field guide from outcrop to close-up"
DESCRIPTION = ("The guide groups photographs alphabetically by rock name, then orders each "
               "group from the widest field of view to the narrowest. Photos of the same "
               "rock at the same scale retain their catalog order.")


def make(n, seed):
    rng = Random(seed)
    rocks = ("Basalt", "Conglomerate", "Gneiss", "Granite", "Limestone",
             "Marble", "Obsidian", "Pumice", "Quartzite", "Rhyolite",
             "Sandstone", "Schist", "Shale", "Siltstone", "Slate")
    widths_mm = (20, 50, 100, 200, 500, 1000, 2000, 5000)
    photos = []
    remaining = 0
    for number in range(1, n + 1):
        # A field stop contributes a short series of views of one rock.
        if not remaining:
            rock = rng.choice(rocks)
            remaining = rng.randint(1, 4)
        photos.append((rock, rng.choice(widths_mm), f"RG-{number:05d}"))
        remaining -= 1
    return tuple(photos)


def primary(row):
    return row[0]


def secondary(row):
    return -row[1]


def limit(n):
    return None
