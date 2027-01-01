"""Look up formatting options in excerpts from four fictional tool manuals.

Each tool styles different parts of a publication. Readers search for
switches from these editions alongside older names for related settings.
Long excerpts revisit the options with different example values.
"""

from random import Random


_TOOLS = (
    ("Book", "title subtitle chapter heading epigraph footnote glossary index spine cover"),
    ("Report", "header footer summary caption legend table graph appendix formula source"),
    ("Slides", "banner bullet quote speaker agenda credit timer panel label note"),
    ("Flyer", "headline tagline price badge date venue map offer address contact"),
)
_SETTINGS = (
    ("font", "Choose a font family", "serif sans mono"),
    ("size", "Set the type size", "10pt 12pt 16pt 24pt"),
    ("weight", "Choose a font weight", "light medium bold"),
    ("slant", "Select the letter style", "roman italic"),
    ("ink", "Set the text color", "black navy clay"),
    ("fill", "Choose a background", "white cream gray"),
    ("align", "Align the lines", "left center right"),
    ("indent", "Indent the first line", "0pt 6pt 12pt"),
    ("leading", "Set the baseline distance", "14pt 18pt 28pt"),
    ("tracking", "Adjust letter spacing", "normal tight loose"),
    ("case", "Change capitalization", "keep upper lower"),
    ("wrap", "Choose how lines break", "word character none"),
    ("padding", "Add space inside the frame", "0mm 2mm 5mm"),
    ("border", "Draw a frame", "none solid dashed"),
    ("width", "Limit the line width", "60mm 90mm auto"),
    ("opacity", "Set visibility", "60 80 100"),
    ("shadow", "Add a text shadow", "off soft hard"),
    ("underline", "Underline the text", "off single double"),
    ("before", "Leave space above", "0pt 4pt 10pt"),
    ("after", "Leave space below", "2pt 6pt 12pt"),
    ("direction", "Set reading direction", "auto ltr rtl"),
    ("kerning", "Adjust letter pairs", "on off"),
    ("hyphenate", "Allow word division", "yes no"),
    ("numbers", "Select a digit style", "tabular proportional"),
)
_OLD = ("typeface", "point-size", "color", "background", "line-height", "caps", "frame", "flow")


def generate(seed, count, length, terms):
    rng = Random(seed)
    books = []
    retired = []
    for tool, parts in _TOOLS:
        entries = []
        for part in parts.split():
            retired.extend(f"--{part}-{old}" for old in _OLD)
            for key, description, choices in _SETTINGS:
                entries.append((f"--{part}-{key}", description, choices.split()))
        rng.shuffle(entries)
        books.append((tool, entries))
    rng.shuffle(books)

    files, options = [], []
    cursor = [0] * len(books)
    for page in range(count):
        book = page % len(books)
        tool, entries = books[book]
        data = bytearray(f"{tool} layout manual | page {page + 1}\n", "ascii")
        for _ in range(length // 32 + 1):
            option, description, choices = entries[cursor[book] % len(entries)]
            example = rng.choice(choices)
            values = ", ".join(choices)
            entry = f"\n{option}={example}\n  {description}. Valid values are {values}.\n"
            data.extend(entry.encode("ascii"))
            if len(data) > length:
                break
            if cursor[book] < len(entries):
                options.append(option)
            cursor[book] += 1
        files.append(bytes(data[:length]))

    old_count = max(2, terms // 4)
    wanted = rng.sample(options, terms - old_count) + rng.sample(retired, old_count)
    rng.shuffle(wanted)
    return tuple(files), tuple(word.encode("ascii") for word in wanted)
