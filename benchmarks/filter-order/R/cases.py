"""Three synthetic text filters. Data generation uses only a local seeded RNG."""
import re
from random import Random
from unicodedata import normalize


def _guide(path):
    return path.startswith("guides/")


def _published(path):
    return "/draft/" not in path


def _markdown(path):
    return path.endswith((".md", ".mdx"))


def _pages(rng):
    # A mixed static-site tree containing source documents and other assets.
    rows = []
    for i in range(8000):
        section = rng.choice(("guides", "guides", "news", "reference", "blog", "examples"))
        language = rng.choice(("de", "en", "fr", "pt"))
        stage = rng.choice(("live", "live", "live", "live", "draft"))
        topic = rng.choice(("planting", "soil", "pots", "mulch", "water", "harvest"))
        ext = rng.choice((".md", ".md", ".mdx", ".pdf", ".svg", ".html", ".png"))
        rows.append(f"{section}/{language}/{stage}/{topic}-{i:05d}{ext}")
    return rows


_REQUEST = re.compile(r"\b(?:return|refund|exchange)\b", re.IGNORECASE)
_REFERENCE = re.compile(r"\b(?:SO|WEB)-[0-9]{6}\b")


def _return_subject(message):
    return message["subject"].startswith(("Return ", "Refund "))


def _mentions_request(message):
    return _REQUEST.search(message["body"]) is not None


def _has_reference(message):
    return _REFERENCE.search(message["body"]) is not None


def _messages(rng):
    # Subject and body often describe the same issue. The receipt may be missing.
    rows = []
    for i in range(3600):
        item = rng.choice(("desk lamp", "coat", "water bottle", "wool scarf", "travel bag"))
        if rng.randrange(4) == 0:
            subject = rng.choice(("Return request", "Refund request", "Return label", "Wrong item"))
            note = rng.choice(("Please send a return label.", "Could I get a refund?",
                               "How do I arrange an exchange?", "Can I return it in store?",
                               "The colour is different from the photo."))
        else:
            subject, note = rng.choice((
                ("Dispatch", "Has it left the warehouse?"),
                ("Availability", "Is the larger size in stock?"),
                ("Instructions", "Could you send a paper copy?"),
                ("Delivery", "Can I update the address?"),
                ("Dimensions", "What are the packed dimensions?"),
                ("Colours", "Does it come in blue?"),
                ("Sizing", "Do you offer an exchange if the size is wrong?"),
            ))
        receipt = rng.choice(("Order SO-{number}.", "Ordered online, WEB-{number}.",
                              "I cannot find my receipt.", "I only have a dispatch email."))
        receipt = receipt.format(number=rng.randrange(100000, 1000000))
        rows.append({"id": 100000 + i, "subject": f"{subject} for a {item}",
                     "body": f"Hello, this is about the {item}. {note} {receipt}"})
    return rows


_COFFEE = re.compile(r"\b(?:coffee|café)\b")


def _coffee_text(notice):
    return _COFFEE.search(normalize("NFKC", notice[1]).casefold()) is not None


def _long_notice(notice):
    return len(notice[1].split()) >= 36


def _weekend(notice):
    return notice[0].startswith(("Saturday ", "Sunday "))


def _notices(rng):
    days = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
    events = ("book swap", "garden tour", "repair workshop", "jazz concert", "street market")
    venues = ("Elm Park", "Pear Hall", "the Old Mill", "Quay Square", "the library")
    details = (
        "Doors open thirty minutes before the advertised start time.",
        "Children are welcome with a parent or another responsible adult.",
        "Bring a reusable cup and something to share with friends.",
        "Free tickets are available from the desk by the entrance.",
        "Volunteers will be on hand to answer questions.",
        "Bicycles can be left in the covered racks nearby.",
        "The organisers will send an update if rain is forecast.",
        "The final session includes a short discussion with the speakers.",
    )
    refreshment = (
        "The café closes at four.", "The CAFE\u0301 has outdoor tables.",
        "Fresh coffee will be available.", "Visit the ＣＡＦÉ after the event.",
        "Water is provided.", "Meet at the former cafeteria entrance.",
        "Local bakers will sell snacks.", "Please bring your own lunch.",
    )
    rows = []
    for i in range(4200):
        title = f"{rng.choice(days)} {rng.choice(events)} at {rng.choice(venues)}"
        paragraphs = rng.sample(details, rng.randrange(1, 7))
        paragraphs.insert(rng.randrange(len(paragraphs) + 1), rng.choice(refreshment))
        rows.append([f"{title} · listing {i + 1}", " ".join(paragraphs)])
    return rows


def cases(seed):
    """Return (name, three unary predicates, distinct input rows) for each filter."""
    rng = Random(seed)
    return [
        ("r-pages", (_guide, _published, _markdown), _pages(rng)),
        ("r-returns", (_return_subject, _mentions_request, _has_reference), _messages(rng)),
        ("r-notices", (_coffee_text, _long_notice, _weekend), _notices(rng)),
    ]
