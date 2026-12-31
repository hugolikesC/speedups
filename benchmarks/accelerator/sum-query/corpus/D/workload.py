"""Target bytes read by isolated checks of a site-wide link panel."""

from operator import itemgetter


SOURCE = "sum(folder[1] * link[3] for folder in folders for link in lengths)"


def direct(data):
    folders = data["folders"]
    lengths = data["lengths"]
    return sum(folder[1] * link[3] for folder in folders for link in lengths)


def specialist(data):
    folders = data["folders"]
    lengths = data["lengths"]
    if not folders or not lengths:
        return 0
    documents = sum(map(itemgetter(1), folders))
    if not documents:
        return 0
    return documents * sum(map(itemgetter(3), lengths))
