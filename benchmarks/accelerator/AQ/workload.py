"""Estimate single-garment parcel bands for batches of catalogue variants."""

from random import Random


# Reference area and area per size grade in square centimetres, fabric
# grams per square metre, and fixed trim grams. Each row is a garment cut.
_CUTS = (
    (6400, 400, 150, 6),     # tee
    (4700, 320, 140, 4),     # vest
    (8300, 460, 165, 8),     # long sleeve
    (10700, 560, 130, 23),   # shirt
    (11900, 610, 310, 42),   # sweatshirt
    (14600, 700, 320, 67),   # hoodie
    (11200, 530, 240, 26),   # joggers
    (13400, 690, 390, 56),   # jeans
    (15200, 740, 160, 18),   # dress
    (16900, 860, 420, 92),   # lined jacket
)
_WRAP = 18


def label():
    return "Clothing catalogue parcel bands"


def score(item):
    cut, grade = divmod(item % 100, 10)
    base, step, density, trim = _CUTS[cut]
    area = base + grade * step
    return (area * density + 9999) // 10000 + trim + _WRAP


def post(value):
    return (value + 49) // 50


def special(payload):
    _, frames = payload
    # Only the final two decimal digits affect either stage. Build every
    # class for this call, rounding directly in units of 50 grams.
    bands = []
    for base, step, density, trim in _CUTS:
        numerator = base * density + (trim + _WRAP) * 10000
        increment = step * density
        for _ in range(10):
            bands.append((numerator + 499999) // 500000)
            numerator += increment

    answers = []
    for _, items in frames:
        answers.append(tuple([bands[item % 100] for item in items]))
    return tuple(answers)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    # The catalogue code ends in two colour digits, one cut and one grade.
    first = 1000 + draw(96000)
    styles = tuple((first + i, draw(10), 2 + draw(7)) for i in range(1024))
    staples = tuple(style * 10000 + colour * 100 + cut * 10 + grade
                    for style, cut, _ in styles[:10]
                    for colour in range(2) for grade in range(3, 7))

    ordinary = []
    for _ in range(28):
        items = []
        for _ in range(140 + draw(100)):
            if draw(5) < 3:
                items.append(staples[draw(len(staples))])
            else:
                style, cut, colours = styles[10 + draw(len(styles) - 10)]
                items.append(style * 10000 + draw(colours) * 100 + cut * 10 + draw(10))
        ordinary.append(((), tuple(items)))

    # A seasonal upload asks for the full colour and size grid of each
    # new style. Each batch contains only complete styles.
    adverse = []
    next_style = first + len(styles)
    for _ in range(24):
        items = []
        for _ in range(5 + draw(3)):
            cut = draw(10)
            for colour in range(3 + draw(2)):
                base = next_style * 10000 + colour * 100 + cut * 10
                items.extend(base + grade for grade in range(10))
            next_style += 1
        adverse.append(((), tuple(items)))

    return {"ordinary": ((), tuple(ordinary)), "adverse": ((), tuple(adverse))}
