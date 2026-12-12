"""Generated recipe archive and handbook navigation for a static site build."""
from functools import partial
from html import escape
from random import Random
from types import MappingProxyType
from unicodedata import combining, normalize


def _requests(names):
    # A renderer receives separate strings, as if reading a new page description.
    return [name.encode("ascii").decode("ascii") for name in names]


def _archive(draw):
    styles = ("Café-style", "Herb & lemon", "5-spice", "Chilli–lime", "Quick",
              "Oven-roasted", "Ginger & soy", "Smoky")
    ingredients = ("red pepper", "pumpkin", "jalapeño", "mushroom", "corn",
                   "chickpea", "carrot", "potato")
    dishes = ("soup", "rice", "tacos", "pasta", "toast", "bowl")
    notes = ("", " (30 minutes)", " with crème fraîche", " — for two")
    first = 12 * 2022 + draw.randrange(12)
    serial = draw.randrange(1000, 9000)
    posts, months = {}, []
    for offset in range(18):
        year, month = divmod(first + offset, 12)
        date = f"{year:04d}/{month+1:02d}"
        entries = []
        for _ in range(draw.randrange(30, 56)):
            serial += 1
            name = f"post-{serial}"
            title = " ".join(draw.choice(words) for words in (styles, ingredients, dishes))
            posts[name] = date, title + draw.choice(notes), serial
            entries.append(name)
        months.append(_requests(reversed(entries)))
    return MappingProxyType(posts), months[::-1]


def _permalink(posts, name):
    post = posts.get(name)
    if post is None:
        return None
    date, title, serial = post
    text = normalize("NFD", title.lower())
    words = "".join(c if c.isascii() and c.isalnum() else " "
                    for c in text if not combining(c))
    slug = "-".join(words.split())
    return f"/recipes/{date}/{slug}-{serial}/"


def _handbook(draw):
    header = ("contents", "glossary", "resources")
    footer = ("access", "credits")
    labels = {"contents": "Contents", "glossary": "Glossary", "resources": "Resources",
              "access": "Accessibility", "credits": "Credits"}
    chapters = (("soil", "Soil & compost"), ("beds", "Raised beds"),
                ("seeds", "Seeds & seedlings"), ("pots", "Container gardens"),
                ("water", "Water & drainage"), ("herbs", "Kitchen herbs"),
                ("shade", "Shaded gardens"), ("winter", "Winter growing"))
    topics = (("intro", "First steps"), ("site", "Checking the site"),
              ("tools", "Tools & supplies"), ("layout", "Planning a layout"),
              ("space", "Spaces < 1 m wide"), ("calendar", "Seasonal calendar"),
              ("costs", "Costs & quantities"), ("weekly", "Weekly tasks"),
              ("mistakes", "Common mistakes"), ("notes", "Keeping notes"),
              ("examples", "Worked examples"), ("faq", "Questions & answers"))
    pages = []
    for section, heading in chapters:
        labels[section] = heading
        optional = draw.sample(range(1, len(topics) - 1), draw.randrange(5, 10))
        chapter = []
        for index in (0, *sorted(optional), len(topics) - 1):
            slug, label = topics[index]
            target = f"{section}/{slug}"
            labels[target] = label
            chapter.append(target)
        for i in range(len(chapter)):
            # Current page is plain text. Previous and next also appear below the article.
            sidebar = chapter[:i] + chapter[i+1:]
            neighbors = chapter[max(i-1, 0):i] + chapter[i+1:i+2]
            pages.append(_requests((*header, section, *sidebar, *neighbors, *footer)))
    return MappingProxyType(labels), pages


def _anchor(labels, name):
    label = labels.get(name)
    if label is None:
        return None
    # Only generated lowercase path segments enter href. Escape the text separately.
    return f'<a href="/guide/{name}/">{escape(label, quote=False)}</a>'


def cases(seed):
    """Yield two independent streams in publication order."""
    source = Random(seed)
    posts, months = _archive(Random(source.getrandbits(64)))
    yield "k-recipe-permalinks", partial(_permalink, posts), months
    labels, pages = _handbook(Random(source.getrandbits(64)))
    yield "k-handbook-links", partial(_anchor, labels), pages
