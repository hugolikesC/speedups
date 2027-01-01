"""Proofread fictional interviews about illustrating a model town guide.

Each edited copy has a preferred quotation and spacing style, with occasional
inconsistencies. Editors search for speaker labels and quoted references.
The labels always occur. Doubled abbreviation stops and mismatched quotation
marks are plausible copy errors that the interviews never contain.
"""

from random import Random


LABELS = ("Fig.", "Pl.", "Ch.", "Ref.", "Sec.", "Vol.", "No.", "p.")
QUOTES = (('"', '"'), ("“", "”"), ("'", "'"), ('" ', ' "'))
GAPS = (" ", "  ", "\u00a0", "")
SUBJECTS = (
    "mill wheel", "station clock", "garden wall", "bridge railing",
    "harbour steps", "roof tiles", "market stalls", "bakery sign",
    "footpath", "bus shelter", "canal lock", "library window",
)
QUESTIONS = (
    "Where did you find the detail for the {}?",
    "Which drawing did you use for the {}?",
    "What reference did you keep for the {}?",
    "How did you check the scale of the {}?",
)
ANSWERS = (
    "The margin note said {} beside the pencil sketch.",
    "I had {} marked on the studio copy.",
    "My first draft points to {} in the old guide.",
    "We used the photo labelled {} for that.",
)
FOLLOWUPS = (
    "Q. Did it survive the edit?\nA. Only the outline.\n\n",
    "Q. Was it easy to draw?\nA. The shadows took a few tries.\n\n",
    "Q. Is it still there?\nA. Yes, just outside the fold.\n\n",
)


def _copy(rng, number, length):
    page = bytearray(f"Model town guide | Interview copy {number:03d}\n\n".encode())
    style = rng.choice(QUOTES[:3])
    space = rng.choice((" ", " ", "\u00a0"))
    # Each exchange adds more than 64 bytes, even with the shortest choices.
    for _ in range(0, length, 64):
        left, right = style if rng.randrange(6) else rng.choice(QUOTES)
        gap = space if rng.randrange(5) else rng.choice(GAPS)
        ref = f"{left}{rng.choice(LABELS)}{gap}{rng.randint(1, 24)}{right}"
        question = rng.choice(QUESTIONS).format(rng.choice(SUBJECTS))
        answer = rng.choice(ANSWERS).format(ref)
        page.extend(f"Q. {question}\nA. {answer}\n\n".encode())
        if not rng.randrange(3):
            page.extend(rng.choice(FOLLOWUPS).encode())
        if len(page) >= length:
            break
    # Keep a fixed byte budget even when the cut falls inside a curly quote.
    return page[:length].decode(errors="ignore").encode().ljust(length)


def generate(seed, count, length, terms):
    rng = Random(seed)
    files = tuple(_copy(rng, i + 1, length) for i in range(count))
    words = ["Q. ", "A. ", "Fig..", "Ref.."]
    forms = [(left + label + gap, right) for left, right in QUOTES
             for label in LABELS for gap in GAPS]
    prefixes = [prefix for prefix, _ in forms]
    words.extend(rng.sample(prefixes, min(len(prefixes), (terms - 4) // 4)))
    forms.extend((prefix, '"') for prefix in prefixes if prefix.startswith("“"))
    # Sample reference numbers without constructing every possible spelling.
    for item in rng.sample(range(24 * len(forms)), terms - len(words)):
        form, index = divmod(item, 24)
        prefix, ending = forms[form]
        words.append(f"{prefix}{index + 1}{ending}")
    rng.shuffle(words)
    return files, tuple(word.encode() for word in words)
