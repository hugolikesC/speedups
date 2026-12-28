"""Route each version of a print proof by its outstanding editorial notes."""

from random import Random


def label():
    return "Print shop proof notes and review queue"


def _ticket(job, version, data, notes, unfinished):
    if not data:
        action = "await copy"
    elif unfinished:
        action = "repair markup"
    elif notes:
        action = "resolve notes"
    else:
        action = "make proof"
    return job, version, notes, action


def direct(payload):
    replies = []
    for job, version, data in payload:
        cursor = notes = 0
        unfinished = False
        while True:
            begin = data.find(b"[[", cursor)
            if begin < 0:
                break
            notes += 1
            end = data.find(b"]]", begin + 2)
            if end < 0:
                unfinished = True
                break
            cursor = end + 2
        replies.append(_ticket(job, version, data, notes, unfinished))
    return tuple(replies)


def _rules():
    # States 0 and 1 are outside, with 1 remembering a possible opener.
    # States 2 and 3 are inside, with 3 remembering a possible closer.
    left, right = ord("["), ord("]")
    outside = bytearray(256)
    outside[left] = 1
    opening = bytearray(256)
    opening[left] = 2
    inside = bytearray([2]) * 256
    inside[right] = 3
    closing = bytearray(inside)
    closing[right] = 0
    table = tuple(map(bytes, (outside, opening, inside, closing)))
    zero = (0,) * 256
    weight = (0,) * left + (1,) + (0,) * (255 - left)
    return table, (zero, weight, zero, zero)


def integrated(engine, payload):
    table, weights = _rules()
    jobs = {}
    replies = []
    for job, version, data in payload:
        prior = jobs.get(job)
        if prior is None:
            scan = engine.scan(table, weights)
            state, notes = scan.apply(data)
        else:
            old, scan = prior
            a, b, p, q = engine.bounds(old, data)
            state, notes = scan.edit(a, b, data[p:q])
        jobs[job] = data, scan
        replies.append(_ticket(job, version, data, notes, state >= 2))
    return tuple(replies)


def _card(rng, number):
    shade = rng.choice(("Alpine white", "Chalk", "Sea green", "Ink blue", "Warm grey"))
    finish = rng.choice(("smooth", "linen", "laid", "vellum", "satin"))
    weight = rng.choice((120, 140, 160, 180, 220, 250, 300))
    sheet = rng.choice(("450 × 640", "640 × 900", "720 × 1020"))
    use = rng.choice(("folders", "gift tags", "art prints", "brochure covers", "menus"))
    return (f"[S{number:03d}] {shade} {finish}, {weight} gsm\n"
            f"Sheet {sheet} mm  /  Sample use - {use}\n").encode("utf-8")


def _note(rng):
    return rng.choice((b"[[confirm grain direction]]\n", b"[[check stock weight]]\n",
                       b"[[compare with swatch]]\n", b"[[check sheet size]]\n"))


def _versions(rng, turnover):
    # Each job is a booklet of labelled paper swatches.
    cards = [_card(rng, i + 1) for i in range(rng.randint(56, 76))]
    changes = rng.sample(range(len(cards)), rng.randint(1, 3))
    for i in changes:
        cards[i] += _note(rng)
    yield b"".join(cards)

    if turnover:
        # A new stock list and a change to the page order arrive together.
        for i in range(len(cards)):
            if i in changes or rng.randrange(3) == 0:
                cards[i] = _card(rng, i + 1)
        rng.shuffle(cards)
        for i in rng.sample(range(len(cards)), rng.randint(0, 2)):
            cards[i] += _note(rng)
        yield b"".join(cards)
        return

    for i in changes:
        cards[i] = _card(rng, i + 1)
        yield b"".join(cards)

    # An autosave catches a note just before its final bracket is typed.
    i = rng.randrange(len(cards))
    card, note = cards[i], _note(rng)
    cards[i] = card + note[:-2] + b"\n"
    yield b"".join(cards)
    cards[i] = card + note
    yield b"".join(cards)
    cards[i] = _card(rng, i + 1)
    yield b"".join(cards)
    cards.append(_card(rng, len(cards) + 1))
    yield b"".join(cards)


def _stream(rng, turnover):
    first = rng.randrange(1000, 9900)
    jobs = [tuple(_versions(rng, turnover)) for _ in range(9 if turnover else 3)]
    return tuple((first + i, rev + 1, versions[rev])
                 for rev in range(max(map(len, jobs)))
                 for i, versions in enumerate(jobs) if rev < len(versions))


def inputs(seed):
    rng = Random(seed)
    return {"local": _stream(rng, False), "turnover": _stream(rng, True)}
