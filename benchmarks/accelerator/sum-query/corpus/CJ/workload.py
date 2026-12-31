"""Bytes saved by shipping a global link index once per directory."""

from operator import itemgetter


SOURCE = "sum((folder[1] - 1) * (12 + 4 * (page[2] + page[3])) for folder in folders for page in counts)"


def direct(data):
    folders = data["folders"]
    counts = data["counts"]
    return sum((folder[1] - 1) * (12 + 4 * (page[2] + page[3]))
               for folder in folders for page in counts)


def specialist(data):
    folders = data["folders"]
    counts = data["counts"]
    if not counts or not folders:
        return 0
    copies_saved = sum(map(itemgetter(1), folders)) - len(folders)
    if not copies_saved:
        return 0
    outgoing = sum(map(itemgetter(2), counts))
    incoming = sum(map(itemgetter(3), counts))
    return copies_saved * (12 * len(counts) + 4 * (outgoing + incoming))
