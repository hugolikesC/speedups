"""Reproducible local text and queries for exact lexical search."""

import random
from operator import index

_HEAD = (
    "the and of in to for with on from a an at by about this that is as "
    "was are have had has after near before new other two more several "
    "next each every many last first most another same one"
).split()
_TOPICS = tuple(
    line.split()
    for line in (
        "garden soil flower seed plant orchard apple trail pond leaf",
        "concert instrument string music song band piano cello hall stage",
        "harbour beach coast pier tide boat sand wave lighthouse island",
        "market recipe tomato bread flour spice fruit cheese café lunch",
        "railway bus station ticket road bridge track travel train route",
        "library school book reader chapter science art lesson class study",
        "winter summer spring autumn season wind rain snow cloud frost",
        "museum pottery textile craft tool table chair wood paint design",
    )
)

# A lookup table with approximately reciprocal rank weights. The tail
# supplies less frequent words shared across topics.
_VOCABULARY = _HEAD + [f"detail_{i}" for i in range(768)]
_DRAW = tuple(
    word for rank, word in enumerate(_VOCABULARY, 1) for _ in range(1024 // rank)
)

# Length multipliers in quarters, with mean 1 and a longer right tail.
_LENGTHS = (1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4, 4, 5, 6, 8, 12)


def fixture() -> tuple[list[str], list[str]]:
    """Tiny corpus covering repetitions, empty rows, equal scores and Unicode."""
    documents = [
        "",
        "The local library opened at noon.",
        "Garden, garden! A garden by the river.",
        "The local library opened at noon.",
        "Ice, rain and snow",
        "Rain, rain, rain.",
        "The ice on the coast melted after a week of rain and warm wind.",
        "Café Straße Σς K",
        "Cafe\u0301 STRASSE σσ K",
        "north_12 42 station",
        "north-12 42 station",
        "   ...  ",
    ]
    queries = [
        "",
        "!?-",
        "library",
        "NOON library noon",
        "river garden wind",
        "wind river garden",
        "ice rain",
        "rain snow",
        "absent",
        "rain absent",
        "Café",
        "Cafe\u0301",
        "straße strasse",
        "ΣΣ k",
        "north_12",
        "north-12",
        "42",
    ]
    return documents, queries


def workload(
    n: int, *, seed: int = 1729, tokens: int = 64, per_group: int = 16
) -> tuple[list[str], dict[str, list[str]]]:
    """Create n synthetic documents and five equally sized query groups.

    The nominal mean length is tokens, with a three-word minimum so every
    record can carry a common term, a unique term and a group or topic.
    Rare queries match up to three records. Common and mixed queries hit
    every record. Missing queries miss every record. Ties use equal-length
    records with one occurrence of a shared term, spread across the corpus.
    A positive tie needs at least two records.
    """
    n, tokens, per_group = index(n), index(tokens), index(per_group)
    if n < 0 or tokens < 1 or per_group < 0:
        raise ValueError("expected n >= 0, tokens >= 1 and per_group >= 0")
    rng = random.Random(seed)

    bucket_count = min(per_group, max(1, n // 2))
    bucket_size = min(16, max(2, n // (8 * max(1, bucket_count))))
    members = rng.sample(range(n), min(n, bucket_count * bucket_size))
    buckets = {doc: order % bucket_count for order, doc in enumerate(members)}
    documents = []
    for i in range(n):
        topic = rng.choice(_TOPICS)
        if i in buckets:
            group = buckets[i]
            factor = _LENGTHS[(5 * group + 3) % len(_LENGTHS)]
            tag = f"section_{group}"
        else:
            factor = rng.choice(_LENGTHS)
            tag = rng.choice(topic)
        length = max(3, (tokens * factor + 2) // 4)
        words = ["the", f"record_{i}", tag]
        local = (length - 3) // 3
        words.extend(rng.choices(topic, k=local))
        words.extend(rng.choices(_DRAW, k=length - 3 - local))
        documents.append(" ".join(words))

    groups = {name: [] for name in ("rare", "mixed", "common", "missing", "ties")}
    rare_ids = rng.sample(range(n), min(n, per_group))
    for i in range(per_group):
        record = rare_ids[i % n] if n else i
        rare = [f"record_{record}"]
        if n > 1:
            rare.extend(
                f"record_{(record + offset) % n}"
                for offset in rng.sample(range(1, n), min(i % 3, n - 1))
            )
        groups["rare"].append(" ".join(rare))
        topic = rng.choice(_TOPICS)
        mixed = [rare[0], "the", *rng.sample(topic, 1 + i % 3)]
        groups["mixed"].append(" ".join(mixed))
        common = ["the", _HEAD[1 + i % (len(_HEAD) - 1)]]
        common.extend(rng.sample(_HEAD[1:], i % 4))
        groups["common"].append(" ".join(common))
        missing = [f"unseen_{i}_{j}" for j in range(1 + i % 4)]
        groups["missing"].append(" ".join(missing))
        groups["ties"].append(f"section_{i % bucket_count}")
    return documents, groups


_EVENTS = (
    ("Book exchange", "Bring up to five paperbacks. Picture books go on a separate table."),
    ("Bike repairs", "Learn to fix a puncture, check your brakes and adjust a saddle."),
    ("Family choir", "We'll sing in rounds and learn a harmony by ear. No audition needed."),
    ("Seed swap", "Label each envelope with the variety and the year you collected it."),
    ("Local history", "Old photographs trace the tram line from the docks to the hills."),
    ("Watercolours", "Paper and brushes are provided. Please bring a small jar for water."),
    ("Chess club", "Beginners can play a practice round before the tournament starts."),
    ("Bread making", "Take home a sourdough starter and a recipe for your first loaf."),
    ("Night skies", "Find the planets on a star chart before trying the telescope."),
    ("Poetry circle", "Read your own work or listen to a favourite poem in translation."),
)
_PEOPLE = (
    "Asha Park", "Tomás Bell", "Leila Sato", "Zoë Quinnell", "Ravi Liu", "Mira O’Shea",
    "Nora Ellis", "Jules Martin", "Ken Wu", "Salma Díaz", "Iris Tan", "Emil Beck",
)
_VENUES = (
    "Willow Hall", "King's Wharf", "Elm Street Library", "Greenbank Pavilion",
    "Cedar House", "Maple Café", "Northgate School", "Bay Road Community Centre",
)
_NOTICES = (
    "{title} — {where}, {day} ({time}). Hosted by {who}.",
    "{day} • {time} • {where} • {title} with {who}",
    "Join {who} for “{title}” at {where} on {day}. Doors open at {time}.",
    "{where} welcomes {who} this {day} at {time} for a session on {subject}.",
    "New date! “{title}” moves to {day} at {time}. Meet {who} at {where}.",
)
_DETAILS = (
    "Admission is free, but donations help cover supplies.",
    "Please arrive ten minutes early to sign in.",
    "There's a step-free entrance beside the main gate.",
    "The last bus back to town leaves from the corner of River Road.",
    "Children under twelve should come with an adult.",
    "A volunteer will be at the door to answer questions.",
    "If you can't make it, let us know so someone else can take your place.",
)
_OTHER_TASKS = (
    "renew a passport", "hire a kayak", "recycle batteries", "apply for a fishing permit",
    "buy a monthly rail pass", "rent a violin", "donate winter coats", "print a poster",
)


def natural(
    n: int, *, seed: int = 1729, per_group: int = 12
) -> tuple[list[str], dict[str, list[str]]]:
    """Synthetic community notices and searches, with no forced term frequencies.

    Every seventeenth notice repeats an earlier one. Queries use random
    records without looking at scores. Out-of-scope requests can share words
    with real notices, so a lexical match need not answer the question.
    """
    n, per_group = index(n), index(per_group)
    if n < 0 or per_group < 0:
        raise ValueError("expected nonnegative document and query counts")
    rng = random.Random(seed)
    draw = rng.choice
    days = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()
    times = ("8:30 am", "10 am", "noon", "2 pm", "4:15 pm", "6 pm", "7:30 pm")
    records = []
    documents = []
    for i in range(max(1, n)):
        if (i + 1) % 17 == 0:
            other = rng.randrange(i)
            documents.append(documents[other])
            records.append(records[other])
            continue
        title, detail = draw(_EVENTS)
        who, where, day, time = draw(_PEOPLE), draw(_VENUES), draw(days), draw(times)
        records.append((title, who, where, day, time))
        notice = draw(_NOTICES).format(
            title=title, subject=title.lower(), who=who, where=where, day=day, time=time
        )
        extra = draw((0, 0, 1, 1, 1, 2, 2, 3, 4, 6))
        if extra:
            notice = " ".join([notice, detail, *rng.sample(_DETAILS, extra - 1)])
        documents.append(notice)

    groups = {name: [] for name in ("subjects", "names", "questions", "unanswerable")}
    for i in range(per_group):
        title, who, where, day, time = draw(records)
        groups["subjects"].append((title, f"{title} {where}", f"{title} {day}")[i % 3])
        groups["names"].append((who, f"{who} {title}", f"{who} {where}")[i % 3])
        groups["questions"].append((
            f"When does “{title}” start at {where}?",
            f"Where is {who} on {day}?",
            f"What's on at {where} at {time}?",
            f"Who is hosting “{title}” this {day}?",
        )[i % 4])
        task = draw(_OTHER_TASKS)
        groups["unanswerable"].append((
            f"Can I {task} near {where}?",
            f"Where can I {task} on {day}?",
            f"How much does it cost to {task}?",
        )[i % 3])
    return documents if n else [], groups
