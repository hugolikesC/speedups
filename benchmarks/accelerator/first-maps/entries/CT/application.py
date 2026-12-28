"""Sortable catalogue keys for issues of monthly library serials."""

from functools import cache


def label():
    return "Library periodical shelf order"


def unique(seed, n):
    series = ("The North-West", "The Glass Harbor", "Hill & Hollow", "Rail & River",
              "The Copper Coast", "The East Bank", "Stone & Slate", "The Pine Ridge")
    formats = ("Review", "Gazette", "Chronicle", "Journal",
               "Record", "Bulletin", "Observer", "Monthly")
    size = len(series) * len(formats) * 128 * 12
    # The size has prime factors 2 and 3 only. This stride is coprime to both.
    cycle, first = divmod(seed, size)
    stride = 6 * (127 * first + cycle) + 1
    items = []
    for i in range(n):
        title, serial = divmod((first + i * stride) % size, 128 * 12)
        name, form = divmod(title, len(formats))
        year, month = divmod(serial, 12)
        number = year + 1
        roman = ""
        for value, glyph in ((100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
                             (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
            count, number = divmod(number, value)
            roman += glyph * count
        items.append(f"{series[name]} {formats[form]} / {roman} / {month + 1}")
    return tuple(items)


def convert(item):
    title, roman, issue = item.split(" / ")
    name = title.lower().removeprefix("the ").replace("&", "and")
    name = name.replace("-", "_").replace(" ", "_")
    volume = previous = 0
    for symbol in reversed(roman):
        value = (1, 5, 10, 50, 100)["IVXLC".index(symbol)]
        volume += -value if value < previous else value
        previous = value
    return f"{name}/{volume:03d}/{issue.zfill(2)}"


def fast(items):
    if len(items) < 8:
        return tuple(map(convert, items))

    titles = {}
    volumes = {}
    weights = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}

    @cache
    def key(item):
        title, roman, issue = item.split(" / ")
        prefix = titles.get(title)
        if prefix is None:
            name = title.lower().removeprefix("the ").replace("&", "and")
            titles[title] = prefix = name.replace("-", "_").replace(" ", "_") + "/"
        middle = volumes.get(roman)
        if middle is None:
            # Each subtractive pair changes the additive total by twice its low digit.
            number = sum(map(weights.__getitem__, roman))
            if "XL" in roman or "XC" in roman:
                number -= 20
            if "IV" in roman or "IX" in roman:
                number -= 2
            volumes[roman] = middle = f"{number:03d}/"
        return prefix + middle + issue.zfill(2)

    return tuple(map(key, items))
