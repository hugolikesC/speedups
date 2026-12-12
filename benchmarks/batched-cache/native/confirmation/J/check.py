"""Check the two editorial streams without a cache or timing harness."""
from textwrap import fill

import cases


# Direct lookup supplies expected spellings independently of the suffix rules.
PLURALS = {
    "arch": "arches", "badge": "badges", "bell": "bells", "box": "boxes",
    "brush": "brushes", "button": "buttons", "canopy": "canopies",
    "compass": "compasses", "dish": "dishes", "dolly": "dollies",
    "flag": "flags", "fox": "foxes", "goose": "geese", "key": "keys",
    "latch": "latches", "leaf": "leaves", "marker": "markers", "mouse": "mice",
    "patch": "patches", "pouch": "pouches", "pulley": "pulleys",
    "ribbon": "ribbons", "stone": "stones", "token": "tokens", "tray": "trays",
    "trophy": "trophies", "watch": "watches", "wheel": "wheels",
}
LINKS = {
    "band": "border", "border": "band", "disc": "tile", "tile": "disc",
    "frieze": "panel", "panel": "frieze", "stamp": "stencil", "stencil": "stamp",
}


def references():
    assert tuple(PLURALS) == cases.NOUNS
    assert LINKS.keys() == cases.FORMS.keys()
    labels = {colour + " " + noun: colour + " " + spelling
              for colour in cases.COLOURS for noun, spelling in PLURALS.items()}
    cards = {}
    for motif, drawing in cases.MOTIFS.items():
        for form, other in LINKS.items():
            term = motif + " " + form
            description, note, _ = cases.FORMS[form]
            body = fill(description + " with " + drawing + ". " + note, width=36)
            cards[term] = term + " (noun)\n" + body + "\nCompare " + motif + " " + other + "."
            assert all(0 < len(line) <= 36 for line in cards[term].splitlines())
    assert cards["fern tile"] == (
        "fern tile (noun)\nA square inlay with paired leaves on\n"
        "a slender stem. Align the pattern\nwith the tile edges.\nCompare fern disc."
    )
    return labels, cards


def check_pages(name, pages, keys):
    if name == "j-item-plurals":
        assert len(pages) == len(cases.COLOURS) and len(set(keys)) == len(keys)
        for colour, page in zip(cases.COLOURS, pages):
            assert page == sorted(page) and all(k.startswith(colour + " ") for k in page)
        return

    assert len(pages) == 5 * len(cases.MOTIFS) and len(set(keys)) < len(keys)
    topics = []
    for start in range(0, len(pages), 5):
        motifs = []
        for page in pages[start:start + 5]:
            assert len(page) % 2 == 0
            for key, linked in zip(page[::2], page[1::2]):
                motif, form = key.split()
                assert linked == motif + " " + LINKS[form]
                motifs.append(motif)
        new = list(dict.fromkeys(m for m in motifs if m not in topics))
        assert len(new) == 1 and all(m in topics[-2:] + new for m in motifs)
        topics.extend(new)


def verify(evaluate, key, correct):
    answer = evaluate(key)
    assert type(answer) is str and answer == correct[key], key


def main():
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    expected = references()
    for seed in (325741, 918353):
        streams = list(cases.cases(seed))
        assert all(type(row) is tuple and len(row) == 3 for row in streams)
        assert [row[0] for row in streams] == ["j-item-plurals", "j-gloss-cards"]
        for (name, evaluate, pages), correct in zip(streams, expected):
            assert type(name) is str and type(pages) is list
            assert all(type(page) is list and page for page in pages)
            assert len(set(map(id, pages))) == len(pages)
            keys = [key for page in pages for key in page]
            assert 450 <= len(keys) <= 1800 and all(type(k) is str for k in keys)
            assert len(set(map(id, keys))) == len(keys)
            check_pages(name, pages, keys)
            for key in keys:
                verify(evaluate, key, correct)
            for key in reversed(keys):
                verify(evaluate, key, correct)
            for key in correct:
                verify(evaluate, key, correct)
            assert evaluate("unknown term") is None
        assert streams == list(cases.cases(seed))
    print("Both seeds passed all stream, spelling and glossary checks.")


if __name__ == "__main__":
    main()
