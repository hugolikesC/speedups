from random import Random


TITLE = "Seaside gift shop search highlight"
DESCRIPTION = "The shop highlights the first souvenir by ascending match tier and then by supplier title with case and spacing normalized, keeping feed order on ties."

_MOTIFS = ("Sea Glass", "Tide Pool", "Harbour Lights", "Beach Hut", "Sailboat", "Sand Dune")
_GOODS = ("Mug", "Tea Towel", "Tote Bag", "Notebook", "Enamel Pin", "Coaster")
_COLOURS = ("navy", "cream", "teal", "sky blue", "sand")


def make(n, seed):
    rng = Random(seed)
    rows = []
    tier = 1
    while len(rows) < n:
        left = n - len(rows)
        count = left if left <= 64 else rng.randint(16, min(64, left - 16))
        for _ in range(count):
            title = rng.choice(_MOTIFS) + rng.choice((" ", " ", "  ")) + rng.choice(_GOODS)
            if rng.randrange(4) == 0:
                title = " " + title.upper() + " "
            rows.append((tier, title, rng.choice(_COLOURS), 10000 + len(rows)))
        tier += 1
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return " ".join(row[1].casefold().split())


def limit(n):
    return 1
