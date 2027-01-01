"""Look for nursery catalogue labels in descriptions of garden collections.

Cultivars have invented two-word names. The planting list includes part of
the catalogue and some older stock. The other catalogue entries have yet
to be planted. Neighbouring beds often mention the same cultivars.
"""

from random import Random


_GENERA = ("Iris", "Dahlia", "Phlox", "Rosa", "Aster", "Hosta", "Paeonia", "Tulipa")
_COLOURS = (
    "Apricot", "Golden", "Pearl", "Silver", "Lemon", "Plum", "Coral", "Honey",
    "Ivory", "Peach", "Amber", "Copper", "Rose", "Ruby", "Lavender", "Scarlet",
)
_NAMES = (
    "Lantern", "Song", "Mist", "Sail", "Star", "Fountain", "Ribbon", "Dawn",
    "Feather", "Bell", "Cascade", "Dusk", "Gleam", "Cloud", "Moon", "Kite",
)
_PLACES = (
    "beside the pond", "along the gravel walk", "at the orchard gate",
    "below the terrace", "by the sundial", "near the potting shed",
)
_NOTES = (
    "The planting follows the curve of the path.",
    "The labels face the lower path.",
    "A narrow strip of lawn separates the two groups.",
    "The display repeats the planting on the upper terrace.",
    "Both groups came from the nursery trial beds.",
)


def _label(index):
    variety, name = divmod(index, len(_NAMES))
    genus, colour = divmod(variety, len(_COLOURS))
    return f"{_GENERA[genus]} '{_COLOURS[colour]} {_NAMES[name]}'"


def generate(seed, count, length, terms):
    rng = Random(seed)
    choices = len(_GENERA) * len(_COLOURS) * len(_NAMES)
    stock = rng.sample(range(choices), terms + max(8, terms // 3))
    catalogue = [_label(i) for i in stock[:terms]]
    planted = catalogue[:2 * terms // 3] + [_label(i) for i in stock[terms:]]
    rng.shuffle(planted)

    files = []
    stock_ring = planted + planted
    for garden in range(1, count + 1):
        # Nearby gardens draw from overlapping selections of the stock.
        start = (garden - 1) * len(planted) // count
        selection = stock_ring[start:start + len(planted) // 2]
        page = bytearray(f"Garden collection {garden}  |  Border plantings\n", "ascii")
        for bed in range(1, length // 80 + 2):
            position = (bed - 1) % len(selection)
            if bed > 1 and position == 0:
                rng.shuffle(selection)
            first = selection[position]
            second = selection[(position + rng.randint(1, 4)) % len(selection)]
            note = (
                f"Bed {bed} {rng.choice(_PLACES)}\n"
                f"A group of {rng.randint(3, 12)} {first} grows alongside {second}. "
                f"{rng.choice(_NOTES)}\n\n"
            )
            page.extend(note.encode("ascii"))
            if len(page) >= length:
                break
        files.append(bytes(page[:length]))

    rng.shuffle(catalogue)
    return tuple(files), tuple(label.encode("ascii") for label in catalogue)
