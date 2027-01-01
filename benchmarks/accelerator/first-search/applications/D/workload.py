"""Fixed-size pages from a cookbook of grain bowls, clipped at the page edge.

A shopping list includes plain ingredient names and more specific labels
such as "toasted almonds". Cards give preparation separately, so the labels
miss. The first card supplies two of the plain names in every search.
"""

from random import Random


# Each shelf pairs a shopping-list qualifier with the names on the cards.
SHELVES = (
    ("cooked", "brown rice|wild rice|red rice|jasmine rice|basmati rice|millet|"
     "quinoa|farro|pearl barley|couscous|bulgur|wheat berries|buckwheat|"
     "black rice|freekeh|spelt|sorghum|oat groats"),
    ("cooked", "chickpeas|black beans|butter beans|edamame|green lentils|"
     "kidney beans|cannellini beans|navy beans|pinto beans|green peas|"
     "black lentils|mung beans|brown lentils|fava beans|black-eyed peas|"
     "adzuki beans|borlotti beans|lima beans"),
    ("roasted", "carrots|sweet potato|squash|pumpkin|turnips|broccoli|"
     "cauliflower|parsnips|leeks|red onions|eggplant|beets|fennel|"
     "mushrooms|zucchini|red peppers|brussels sprouts|new potatoes"),
    ("fresh", "spinach|kale|arugula|watercress|romaine|red cabbage|endive|"
     "radicchio|chard|mustard greens|butter lettuce|pea shoots|bok choy|"
     "napa cabbage|lamb's lettuce|mizuna|green cabbage|baby lettuce"),
    ("sliced", "radishes|cucumber|avocado|bell peppers|scallions|tomatoes|"
     "celery|shallots|snap peas|daikon|kohlrabi|apples|pears|peaches|"
     "figs|oranges|plums|strawberries"),
    ("chopped", "mint|parsley|basil|chives|dill|tarragon|cilantro|thyme|"
     "chervil|oregano|marjoram|lemon balm|flat-leaf parsley|garlic chives"),
    ("toasted", "almonds|pumpkin seeds|walnuts|sesame seeds|peanuts|hazelnuts|"
     "cashews|pine nuts|pistachios|pecans|sunflower seeds|coconut flakes|"
     "macadamia nuts|hemp hearts|flax seeds|black sesame seeds"),
    ("cold-pressed", "olive oil|avocado oil|sesame oil|sunflower oil|walnut oil|"
     "hemp oil|peanut oil|grapeseed oil|pumpkin seed oil|almond oil|flaxseed oil"),
    ("organic", "lemon juice|lime juice|orange juice|rice vinegar|sherry vinegar|"
     "apple cider vinegar|balsamic vinegar|red wine vinegar|white wine vinegar|"
     "grapefruit juice|pomegranate juice|yuzu juice|champagne vinegar"),
)


def _card(number, items, servings):
    grain, beans, veg, greens, garnish, herb, crunch, oil, acid = items
    return (
        f"Recipe {number:04d} | {grain} and {beans} bowls\nServes {servings}\n"
        f"Base | {120 * servings} g {grain}, {80 * servings} g {beans}, both cooked\n"
        f"Vegetables | {90 * servings} g {veg}, {40 * servings} g {greens}\n"
        f"To finish | {50 * servings} g {garnish}, {12 * servings} g {crunch}\n"
        f"Dressing | {15 * servings} ml {oil}, {8 * servings} ml {acid}, "
        f"{3 * servings} g {herb}\n"
        f"Roast the {veg} until tender. Wash the {greens} and keep the leaves raw. "
        "Whisk the dressing and toss half through the warm grains and beans. "
        "Divide among bowls, add the toppings and spoon over the rest.\n\n"
    ).encode("ascii")


def generate(seed, count, length, terms):
    rng = Random(seed)
    groups = [names.split("|") for _, names in SHELVES]
    items = [rng.choice(group) for group in groups]
    featured = items[:2]
    files = []
    number = 1
    for _ in range(count):
        page = bytearray()
        for _ in range(length // 300 + 1):  # Each card exceeds 300 bytes.
            page.extend(_card(number, items, rng.randint(2, 6)))
            number += 1
            items = [rng.choice(group) for group in groups]
            if len(page) >= length:
                break
        files.append(bytes(page[:length]))

    plain = [name for group in groups for name in group if name not in featured]
    labels = [tag + " " + name for (tag, _), group in zip(SHELVES, groups)
              for name in group]
    words = featured + rng.sample(plain, terms // 2 - 2)
    words.extend(rng.sample(labels, terms - len(words)))
    rng.shuffle(words)
    return tuple(files), tuple(word.encode("ascii") for word in words)
