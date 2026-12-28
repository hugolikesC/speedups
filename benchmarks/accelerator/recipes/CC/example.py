"""Match cards for the clubs most discussed on a league help board."""

from collections import Counter
from random import Random


def label():
    return "League match cards for the most mentioned clubs"


_TOPICS = (
    b"Where is the latest fixture list?",
    b"Please confirm the court number",
    b"Which entrance leads to the court?",
    b"Has the kickoff time changed?",
    b"Where can we see the final score?",
    b"Does the printed schedule still apply?",
    b"Which match is on the main scoreboard?",
    b"Can we check the score sheet?",
)


def _question(rng, game, number):
    home, away, _ = game
    subject = rng.choice((home, away, home + b"/" + away))
    return b"[%04d] %s - %s\n" % (number, subject, rng.choice(_TOPICS))


def _round(rng, turnover):
    clubs = tuple(area + b"_" + badge
                  for area in b"Bay Elm Hill Mill Lake Vale Port Oak".split()
                  for badge in b"Foxes Kites Owls Stars".split())
    sides = rng.sample(clubs, len(clubs))
    slots = [(540 + 60 * (i // 4), b"Court %d" % (i % 4 + 1))
             for i in range(len(sides) // 2)]
    draw = tuple((sides[2*i], sides[2*i+1], slot) for i, slot in enumerate(slots))
    order = list(range(len(draw)))
    frames = []
    posts = []
    for edition in range(4 + len(draw)):
        if edition == 0:
            changes = ()
        elif edition < 4:
            # Move two matches between courts or exchange two kickoff times.
            group = rng.randrange(4)
            a, b = rng.sample(range(4), 2)
            if edition % 2:
                i, j = group * 4 + a, group * 4 + b
            else:
                i, j = a * 4 + group, b * 4 + group
            order[i], order[j] = order[j], order[i]
            affected = (order[i], order[j])
            changes = tuple((f"slot{order[t]}", slots[t]) for t in (i, j))
        else:
            match = order[edition - 4]
            affected = (match,)
            changes = ((f"score{match}", (rng.randrange(7), rng.randrange(7))),)

        if turnover or not posts:
            games = rng.sample(draw, 8) if turnover else draw
            posts = [_question(rng, rng.choice(games), number)
                     for number in range(1, 89)]
        else:
            for index in affected:
                posts.append(_question(rng, draw[index], len(posts) + 1))
        frames.append((b"".join(posts), changes))
    return (clubs, 10, draw), tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _round(rng, False), "turnover": _round(rng, True)}


def _fixtures(draw):
    routes = {}
    fields = {}
    for i, (home, away, slot) in enumerate(draw):
        when, result = f"slot{i}", f"score{i}"
        routes[home] = routes[away] = (home, away, when, result)
        fields[when] = slot
        fields[result] = None
    return routes, fields


def _details(route, read):
    home, away, when, result = route
    score = read(result)
    return home, away, read(when) if score is None else None, score


def _card(details):
    home, away, slot, score = details
    if score is not None:
        return b"%s %d-%d %s (final)" % (home, score[0], score[1], away)
    minute, venue = slot
    return b"%s v %s | %02d:%02d | %s" % (home, away, minute // 60, minute % 60, venue)


def direct(payload):
    (clubs, k, draw), frames = payload
    routes, fields = _fixtures(draw)
    read = fields.__getitem__
    separators = bytes(c if 65 <= c <= 90 or 97 <= c <= 122 or 48 <= c <= 57 or c == 95
                       else 32 for c in range(256))
    replies = []
    for board, changes in frames:
        fields.update(changes)
        counts = Counter(board.translate(separators).split())
        selected = sorted(clubs, key=counts.__getitem__, reverse=True)[:k]
        replies.append(tuple((club, _card(_details(routes[club], read))) for club in selected))
    return tuple(replies)


def integrated(engine, payload):
    (clubs, k, draw), frames = payload
    routes, fields = _fixtures(draw)
    mentions = engine.words(clubs, k)

    def lookup(club, read):
        return _details(routes[club], read)

    cards = engine.watch(lookup, fields).then(_card)
    replies = []
    for board, changes in frames:
        selected = tuple(clubs[i] for i in mentions.apply(board))
        replies.append(tuple(zip(selected, cards.apply(selected, dict(changes)))))
    return tuple(replies)
