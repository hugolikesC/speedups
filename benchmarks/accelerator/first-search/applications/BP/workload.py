"""Look up a reading list in fixed-size excerpts of a regional book catalogue.

About a third of the titles come from complete entries, each listed once.
The rest use the same subjects and place names but are withheld from the
catalogue. Even a clipped final entry cannot contain a withheld title.
"""

from random import Random


_SUBJECTS = (
    "A History of {}", "Walking around {}", "Day Trips to {}", "Postcards from {}",
    "Wildflowers of {}", "Garden Birds of {}", "The Old Roads of {}",
    "Lost Railways of {}", "The Markets of {}", "Tales from {}",
    "Sketches of {}", "Family Trails near {}", "Working Life in {}",
    "Trees of {}", "A Naturalist in {}", "Waterways of {}", "Legends of {}",
    "Historic Houses of {}", "A Weekend in {}", "Letters from {}",
    "{} in Winter", "{} by Bicycle", "{} after Dark", "{} on Foot",
    "{} through a Lens", "{} Then and Now", "{} in Watercolour", "{} Remembered",
)
_NAMES = (
    "Amber", "Aspen", "Ash", "Barley", "Birch", "Bracken", "Cedar",
    "Chalk", "Cherry", "Clay", "Clover", "Copper", "Elm", "Fern",
    "Flint", "Fox", "Hazel", "Heather", "Hickory", "Holly", "Iron",
    "Juniper", "Laurel", "Linden", "Maple", "Mist", "Moss", "Oak",
    "Olive", "Otter", "Pine", "Quartz", "Raven", "Reed", "Robin",
    "Rose", "Rowan", "Silver", "Slate", "Snow", "Spruce", "Stone",
    "Swan", "Thorn", "Walnut", "Willow", "Winter", "Yew",
)
_PLACES = (
    "Bank", "Bay", "Bluff", "Bridge", "Brook", "Cape", "Cliff",
    "Cove", "Creek", "Downs", "Falls", "Fen", "Field", "Glen",
    "Grove", "Harbour", "Heights", "Hill", "Hollow", "Island", "Lake",
    "Landing", "Lodge", "Marsh", "Mill", "Park", "Point", "Port",
    "Ridge", "Shore", "Sound", "Springs", "Vale", "Woods",
)
_BINDINGS = ("cloth", "paperback", "hardback", "spiral bound")


def _title(number):
    region, subject = divmod(number, len(_SUBJECTS))
    name, place = divmod(region, len(_PLACES))
    location = _NAMES[name] + " " + _PLACES[place]
    return _SUBJECTS[subject].format(location).encode("ascii")


def generate(seed, count, length, terms):
    rng = Random(seed)
    present = max(2, terms // 3)
    absent = terms - present
    # Every entry is longer than 40 bytes, including publication details.
    per_page = length // 40 + 1
    titles = len(_NAMES) * len(_PLACES) * len(_SUBJECTS)
    numbers = iter(rng.sample(range(titles), absent + count * per_page))
    words = [_title(next(numbers)) for _ in range(absent)]
    complete = []
    files = []
    for page in range(1, count + 1):
        data = bytearray(f"Regional catalogue | page {page:04d}\n", "ascii")
        for _ in range(per_page):
            number = next(numbers)
            title = _title(number)
            year = rng.randint(1960, 2025)
            binding = rng.choice(_BINDINGS)
            pages = 8 * rng.randint(6, 55)
            data.extend(f"R{number:05d} | ".encode("ascii"))
            data.extend(title)
            data.extend(f" | {year} | {binding} | {pages} pages\n".encode("ascii"))
            if len(data) <= length:
                complete.append(title)
            if len(data) >= length:
                break
        files.append(bytes(data[:length]))
    words.extend(rng.sample(complete, present))
    rng.shuffle(words)
    return tuple(files), tuple(words)
