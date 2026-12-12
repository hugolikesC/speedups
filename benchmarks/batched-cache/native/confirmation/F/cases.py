"""Ingredient suggestions and scaled recipe cards from a synthetic cookbook."""

from itertools import product
from random import Random
from types import MappingProxyType


# Family, unit and varieties in the editor's ingredient index.
PANTRY = (
    ("beans", "g", ("black", "butter", "cannellini", "kidney", "pinto", "white")),
    ("broth", "mL", ("beef", "chicken", "mushroom", "vegetable")),
    ("cabbage", "g", ("green", "napa", "red", "savoy")),
    ("carrots", "g", ("baby", "orange", "purple", "yellow")),
    ("corn", "g", ("baby", "sweet", "white")),
    ("lentils", "g", ("black", "brown", "green", "red", "yellow")),
    ("lettuce", "g", ("butterhead", "iceberg", "leaf", "romaine")),
    ("oil", "mL", ("olive", "peanut", "sesame", "sunflower")),
    ("onions", "g", ("brown", "red", "spring", "white", "yellow")),
    ("peppers", "g", ("green", "orange", "red", "yellow")),
    ("potatoes", "g", ("red", "russet", "sweet", "white")),
    ("radishes", "g", ("black", "daikon", "red", "watermelon")),
    ("rice", "g", ("arborio", "basmati", "brown", "jasmine", "wild")),
    ("squash", "g", ("acorn", "butternut", "spaghetti")),
    ("stock", "mL", ("chicken", "fish", "vegetable")),
    ("tofu", "g", ("firm", "silken", "smoked")),
    ("tomatoes", "g", ("beefsteak", "cherry", "plum", "vine")),
)


def _picker(seed):
    rng = Random(seed)
    rows = sorted((family, variety, unit) for family, unit, varieties in PANTRY
                  for variety in varieties)
    index = MappingProxyType({f"{f}/{v}": (f, v, u) for f, v, u in rows})

    def label(key):
        row = index.get(key)
        if row is None:
            return None
        family, variety, unit = row
        return f"{family}, {variety} ({unit})"

    batches = []
    for _ in range(60):
        family, variety, _unit = rng.choice(rows)
        for query in (family[0], family, family + " " + variety[0]):
            hits = [f"{f}/{v}" for f, v, _ in rows if (f + " " + v).startswith(query)]
            batches.append(hits[:10])
    return "f-ingredient-picker", label, batches


GRAINS = ("barley", "brown rice", "bulgur", "couscous", "quinoa", "wild rice")
PROTEINS = ("black beans", "butter beans", "chickpeas", "green lentils",
            "smoked tofu", "white beans")
VEGETABLES = ("broccoli", "charred corn", "green beans", "peas", "red cabbage",
              "roasted carrots", "roasted squash", "tomatoes")


def _book(seed):
    rng = Random(seed + 1)
    entries = []
    options = list(product(GRAINS, PROTEINS, VEGETABLES))
    for number, (grain, protein, veg) in enumerate(rng.sample(options, 180), 1):
        title = f"{grain.capitalize()} bowl with {protein} and {veg}"
        base = rng.choice((2, 3, 4, 6))
        dressing = rng.choice(("herb dressing", "lemon dressing", "sesame dressing"))
        topping = rng.choice(("pine nuts", "pumpkin seeds", "chopped parsley"))
        # Source quantities are recorded in multiples of five grams or mL.
        lines = (("cooked " + grain, "g", 20, 32), (protein, "g", 12, 22),
                 (veg, "g", 14, 24), (dressing, "mL", 2, 5), (topping, "g", 1, 3))
        parts = tuple((name, unit, 5 * rng.randint(low * base, high * base))
                      for name, unit, low, high in lines)
        entries.append((f"R{number:03d}", grain, title, base, parts))
    return tuple(entries)


def _cards(seed):
    entries = _book(seed)
    recipes = MappingProxyType({code: (title, base, parts)
                                for code, _, title, base, parts in entries})

    def card(key):
        code, _, size = key.partition("/")
        row = recipes.get(code)
        if row is None or size not in ("2", "4", "6"):
            return None
        title, base, parts = row
        servings = int(size)
        lines = [f"{title} | serves {servings}"]
        for name, unit, amount in parts:
            scaled = (2 * amount * servings + base) // (2 * base)
            lines.append(f"{scaled} {unit} {name}")
        return "\n".join(lines)

    contents = sorted(entries, key=lambda row: row[2])
    chapters = [[code for code, group, *_ in contents if group == grain] for grain in GRAINS]
    review = [row[0] for row in sorted(contents, key=lambda row: -len(row[2]))
              if len(row[2]) > 44]
    batches = [[f"{code}/{size}" for code in page]
               for size in (2, 4, 6) for page in chapters + [review] if page]
    return "f-recipe-cards", card, batches


def cases(seed):
    """Yield independent views in a fixed order, with requests ready to replay."""
    yield _picker(seed)
    yield _cards(seed)
