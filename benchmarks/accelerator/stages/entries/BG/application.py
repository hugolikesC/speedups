"""Produce sortable page labels for a periodical index."""


def label():
    return "Sortable page labels for periodical index links"


def make(seed, n, k):
    journals = (
        "The Folded Sheet", "An Index of Colour", "Finishes and Forms",
        "Paper and Ink", "The Joinery Review", "A Letterpress Journal",
        "Pattern Studies", "Light and Line",
    )
    first_volume = 1 + (seed // 8192) % 60
    rows = []
    for i in range(n):
        # An odd stride permutes the 8192 pages in this catalogue.
        slot = (seed + 719 * (i % k)) % 8192
        edition, page = divmod(slot, 64)
        run, issue = divmod(edition, 4)
        journal, offset = divmod(run, 4)
        title = journals[journal]
        volume = first_volume + offset
        rows.append(f"link-{seed}-{i + 1}|{title}/{volume}/{issue + 1}/{page + 1}")
    return tuple(rows)


def prepare(item):
    return item.partition("|")[2]


def _heading(title, volume, issue):
    title = " ".join(title.upper().split())
    first, _, rest = title.partition(" ")
    if rest and first in ("A", "AN", "THE"):
        title = f"{rest}, {first}"
    return f"{title}  Vol {volume.zfill(3)} No {issue.zfill(2)} p. "


def finish(value):
    title, volume, issue, page = value.split("/")
    return _heading(title, volume, issue) + page.zfill(4)


def fast(items):
    pages = {}
    headings = {}
    labels = []
    for item in items:
        reference = item.partition("|")[2]
        text = pages.get(reference)
        if text is None:
            edition, _, page = reference.rpartition("/")
            prefix = headings.get(edition)
            if prefix is None:
                title, volume, issue = edition.split("/")
                prefix = _heading(title, volume, issue)
                headings[edition] = prefix
            text = prefix + page.zfill(4)
            pages[reference] = text
        labels.append(text)
    return tuple(labels)
