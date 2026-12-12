"""Fresh editing, review layout and catalog search batches."""

from random import Random
from unicodedata import normalize


def trim(line):
    """Strip trailing ASCII spaces and tabs without touching indentation."""
    return line.rstrip(" \t")


def _tasks(seed):
    rng = Random(seed)
    labels = ("Check links", "Review draft", "Relire le résumé", "見出しを確認")
    endings = ("", "", "", "", "", " ", "\t", " \t")
    start = 100000 + int(rng.random() * 800000)
    lines = []
    for number in range(start, start + 2048):
        choice = int(rng.random() * 32)
        lines.append(f"  {labels[choice % 4]} #{number}{endings[choice // 4]}")
    return lines


def layout_key(row):
    """A source line number affects navigation but not the visible comment."""
    return row[1], row[2]


def wrap(row):
    """Wrap a review comment as a hanging bullet. Hide empty comments."""
    _, text, width = row
    lines, line = [], ""
    for word in text.split():
        if line and len(line) + 1 + len(word) > width - 2:
            lines.append(line)
            line = ""
        line = line + " " + word if line else word
    if not line:
        return None
    lines.append(line)
    return "- " + "\n  ".join(lines)


def _comments(seed):
    rng = Random(seed)
    subjects = ("table caption", "page title", "heading", "date", "figure label", "footnote")
    sources = ("original notes", "latest export", "style guide")
    number = 1000 + int(rng.random() * 7000)
    rows = []
    for section in range(12):
        width = (42, 64)[section % 2]
        # Different sections contain different shares of personal annotations.
        custom = (0.75, 0.20, 0.45)[(section // 2) % 3]
        for _ in range(32):
            number += 1 + int(3 * rng.random())
            subject = subjects[int(rng.random() * len(subjects))]
            source = sources[int(rng.random() * len(sources))]
            body = (f"Check the {subject} against the {source} before approval.\n"
                    "Keep the wording consistent throughout this section.")
            kind = rng.random()
            if kind < 0.04:
                body = " " * (2 + int(3 * rng.random()))
            elif kind < custom + 0.04:
                body += f"\tCompare the text near line {number}."
            rows.append([number, body, width])
    return rows


def search_key(raw):
    """Build a punctuation-free ASCII search field for a Latin catalog."""
    text = normalize("NFKD", raw.decode("utf-8"))
    ascii_text = text.encode("ascii", "ignore").decode("ascii").lower()
    words = "".join(ch if ch.isalnum() else " " for ch in ascii_text)
    return " ".join(words.split())


def _catalog(seed):
    rng = Random(seed)
    families = ("Café du Marché", "Thé des Alpes", "Crème brûlée", "Chocolat épicé")
    styles = ("Édition d'été", "Réserve", "Classique", "Sélection")
    start = 1000 + int(8000 * rng.random())
    order = list(range(64)) * 12
    # Shuffle numeric identifiers before building a separate byte string per row.
    for end in range(len(order) - 1, 0, -1):
        pick = int(rng.random() * (end + 1))
        order[end], order[pick] = order[pick], order[end]
    return [
        (f"  {families[i % 4]}\u00a0/ {styles[(i // 4) % 4]} "
         f"- Série {start + i}\t({100 * (1 + i // 16)} g)  ").encode("utf-8")
        for i in order
    ]


def cases(seed):
    """Yield (name, operation, fresh batch factory, optional reuse key)."""
    token = repr(seed)
    yield "i-trim", trim, lambda: _tasks("tasks " + token), None
    yield "i-review-wrap", wrap, lambda: _comments("review " + token), layout_key
    yield "i-catalog", search_key, lambda: _catalog("catalog " + token), None
