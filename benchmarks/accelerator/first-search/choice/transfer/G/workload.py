"""Search typeset tables of contents for a kitchen gardening series.

Each proof lists crop chapters and numbered sections in typesetting order.
An editor checks headings from a shared index that also covers fruit books.
The vegetable and herb proofs omit the orchard chapters entirely.
"""

from random import Random


CROPS = (
    "carrots", "parsnips", "radishes", "beets", "turnips", "potatoes",
    "onions", "spring onions", "leeks", "garlic", "shallots", "chives",
    "peas", "snow peas", "runner beans", "broad beans", "corn", "okra",
    "cucumbers", "zucchini", "pumpkins", "winter squash", "tomatoes", "peppers",
    "eggplants", "tomatillos", "kale", "cabbage", "cauliflower", "broccoli",
    "chard", "spinach", "lettuce", "endive", "arugula", "watercress",
    "basil", "parsley", "thyme", "dill", "fennel", "mint",
    "rosemary", "sage", "oregano", "cilantro", "tarragon", "sorrel",
)
FRUIT = ("apples", "pears", "peaches", "plums", "cherries", "apricots",
         "figs", "nectarines", "quinces", "lemons", "oranges", "limes")
SECTIONS = (
    "Choosing varieties of {}", "Where to grow {}", "Preparing soil for {}",
    "Planting {}", "Spacing {}", "Growing {} in containers", "Watering {}",
    "Feeding {}", "Mulching {}", "Weeding around {}", "Protecting {} from frost",
    "Shading {} in summer", "Pests of {}", "Common diseases of {}",
    "Signs of stress in {}", "When to harvest {}", "Harvesting {} by hand",
    "Storing fresh {}", "Cooking with {}", "Preserving {}",
)


def _entry(level, number, title, page):
    line = "\\contentsline {%s}{\\numberline {%s}%s}{%d}{%s.%s}%%\n"
    return (line % (level, number, title, page, level, number)).encode("ascii")


def generate(seed, count, length, terms):
    rng = Random(seed)
    leads = rng.sample(CROPS, len(CROPS))
    files = []
    for volume in range(count):
        body = bytearray(f"% Kitchen garden handbook, volume {volume + 1}\n".encode())
        first = leads[volume % len(leads)]
        others = [crop for crop in CROPS if crop != first]
        rng.shuffle(others)
        page = rng.randint(3, 9)
        for chapter, crop in enumerate([first] + others, 1):
            body.extend(_entry("chapter", chapter, f"Growing {crop}", page))
            topics = [0] + sorted(rng.sample(range(1, len(SECTIONS)), 17))
            for section, topic in enumerate(topics, 1):
                title = SECTIONS[topic].format(crop)
                number = f"{chapter}.{section}"
                body.extend(_entry("section", number, title, page))
                if len(body) >= length:
                    break
                page += rng.randint(1, 3)
            if len(body) >= length:
                break
        files.append(bytes(body[:length]).ljust(length))

    # Every chapter opens with a section on choosing varieties.
    varieties = leads[:2] + rng.sample(FRUIT, 2)
    headings = [SECTIONS[0].format(crop) for crop in varieties]
    crops = CROPS + FRUIT
    topics = ("Growing {}",) + SECTIONS[1:]
    slots = range(len(crops) * len(topics))
    for slot in rng.sample(slots, terms - len(headings)):
        crop, topic = divmod(slot, len(topics))
        headings.append(topics[topic].format(crops[crop]))
    rng.shuffle(headings)
    return tuple(files), tuple(title.encode("ascii") for title in headings)
