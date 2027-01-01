"""Look up model numbers in a series of carton labeller parts manuals.

The parts desk checks a list of current models and proposed revisions.
Current codes appear in manual headings and shared parts references.
Each proposed code differs from a current one only in its final digit.
"""

from random import Random


_PARTS = (
    "label guide", "print head", "liner reel", "peel roller",
    "carton sensor", "display panel", "ribbon holder", "feed belt",
    "media spindle", "guide rail", "tension arm", "take-up drum",
)
_VIEWS = ("front view", "side view", "top view", "exploded view")
_NOTES = (
    "The drawing shows the mounting holes and the clearance above the frame.",
    "The illustration omits the cover to show the position of the fasteners.",
    "The parts list below the drawing gives quantities for one assembly.",
    "Letters on the diagram correspond to the labels on the replacement kit.",
    "Dimensions in the detail view are in millimetres.",
)


def generate(seed, count, length, terms):
    rng = Random(seed)
    series = f"LA-{rng.randrange(100, 1000)}"
    pairs = (terms + 1) // 2
    numbers = rng.sample(range(1000, 10000), max(count, pairs))
    models = []
    queries = []
    for number in numbers:
        stem = f"{series}-{number}-R0"
        revision = rng.randint(1, 8)
        code = stem + str(revision)
        models.append(code)
        if len(queries) < terms:
            queries.extend((code, stem + str(revision + 1)))

    queries = queries[:terms]
    rng.shuffle(queries)
    files = []
    for index, model in enumerate(models[:count]):
        # Variants in the same group share assembly drawings.
        start = index - index % 8
        group = models[start:min(start + 8, count)]
        parts = list(_PARTS)
        rng.shuffle(parts)
        text = f"{model}  Carton labeller\nIllustrated parts manual\n"
        for page in range(1, length // 100 + 2):
            part = parts[(page - 1) % len(parts)]
            text += (
                f"\n{model}   Page {page}\n"
                f"{part.title()} ({rng.choice(_VIEWS)})\n"
                f"{rng.choice(_NOTES)}\n"
                f"Drawing {rng.randrange(100, 1000)}   Reference model {rng.choice(group)}\n"
            )
            if len(text) >= length:
                break
        files.append(text[:length].encode("ascii"))
    return tuple(files), tuple(code.encode("ascii") for code in queries)
