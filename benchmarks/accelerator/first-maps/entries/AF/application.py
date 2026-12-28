"""File periodical issues by normalized title, volume and issue number."""

_ONES = ("", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX")
_TENS = ("", "X", "XX", "XXX", "XL", "L", "LX", "LXX", "LXXX", "XC")


def label():
    return "Library filing keys for periodical issues"


def unique(seed, n):
    places = ("Amber Quay", "Birch Hollow", "Cobalt Hill", "Drift Vale",
              "Elm Reach", "Frost Cove", "Glass Fen", "Hazel Point")
    journals = ("Arts Review", "Book Journal", "Craft Gazette", "Design Record",
                "Film Monthly", "Garden Notes", "Music Digest", "Theatre Review")
    count = len(places) * len(journals)
    rows = []
    for i in range(n):
        cycle, slot = divmod(i, count)
        series = (slot + seed) % count
        place, journal = divmod(series, len(journals))
        style = series + seed // count
        gap = "  " if style & 1 else " "
        title = places[place] + gap + journals[journal]
        if style & 2:
            title = "The " + title
        if style & 4:
            title = title.upper()

        # Stagger the holdings of each publication across the catalogue.
        month = (41 * seed + 37 * series + cycle) % (99 * 12)
        year, issue = divmod(month, 12)
        tens, ones = divmod(year + 1, 10)
        roman = _TENS[tens] + _ONES[ones]
        rows.append(f"{title}, Vol. {roman}, No. {issue + 1}")
    return tuple(rows)


def convert(item):
    title, _, edition = item.partition(", Vol. ")
    roman, _, issue = edition.partition(", No. ")
    title = " ".join(title.lower().split()).removeprefix("the ")
    # Read subtractive pairs from right to left.
    symbols = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
    volume = previous = 0
    for letter in reversed(roman):
        value = symbols[letter]
        volume += -value if value < previous else value
        previous = value
    return f"{title} / {volume:02d}.{issue.zfill(2)}"


def fast(items):
    if len(items) < 2:
        return tuple(map(convert, items))
    keys = dict.fromkeys(items)
    if len(keys) == 1:
        return (convert(items[0]),) * len(items)

    titles = {}
    editions = {}
    for item in keys:
        title, _, edition = item.partition(", Vol. ")
        prefix = titles.get(title)
        if prefix is None:
            folded = " ".join(title.lower().split()).removeprefix("the ")
            prefix = titles[title] = folded + " / "

        suffix = editions.get(edition)
        if suffix is None:
            roman, _, issue = edition.partition(", No. ")
            # Only I or V can start a nonempty ones digit, even in IX.
            ones = roman.lstrip("XLC")
            tens = roman[:len(roman) - len(ones)]
            digits = str(_TENS.index(tens)) + str(_ONES.index(ones))
            suffix = editions[edition] = digits + "." + issue.zfill(2)
        keys[item] = prefix + suffix

    if len(keys) == len(items):
        return tuple(keys.values())
    return tuple(map(keys.__getitem__, items))
