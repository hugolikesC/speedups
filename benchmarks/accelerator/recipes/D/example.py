"""Route single-set proofs for the jobs most mentioned in a correction log."""

from collections import Counter
from random import Random


_JOBS = ("Trail_Map", "GalleryFold", "StagePass", "CafeMenu", "ExpoBadge",
         "TideChart", "Poster_A3", "WindowSign", "TramGuide", "ArchiveBox",
         "Folio", "ShelfTags", "Workshop", "ZineCover", "Calendar", "Banner",
         "Booklet", "WallPlan")
_PAPERS = ("plain", "coated", "card")
_NOTES = ("Check the crop marks at the outside edge.",
          "Compare the new heading with the last proof.",
          "Move the caption away from the trim line.",
          "Check that the fine rule prints cleanly.",
          "Review the spacing below the illustration.",
          "Check the alignment of the page number.",
          "Confirm the background extends into the bleed.",
          "Check the type size in the lower panel.")


def label():
    return "Print proof routing from revision notes"


def _job(rng, revision):
    return (revision, rng.choice((1, 2, 4, 5, 6, 8, 12, 16, 24)),
            rng.choice(_PAPERS), rng.choice((False, True)), rng.choice((False, True)))


def _stream(rng, turnover):
    jobs = {name: _job(rng, 1) for name in _JOBS}
    initial = tuple(jobs.items()) + (
        ("plain", 20), ("coated", 10), ("card", 8), ("mono", 90), ("colour", 120))
    frames = []
    for revision in range(20):
        changes = []
        if revision == 0 or turnover:
            focus = rng.sample(_JOBS, 6)
            pool = _JOBS + tuple(focus) * 4
            notes = [f"{rng.choice(pool)} | {rng.choice(_NOTES)}\n"
                     for _ in range(rng.randint(86, 104))]
            if revision:
                for name in focus:
                    jobs[name] = _job(rng, jobs[name][0] + 1)
                    changes.append((name, jobs[name]))
        else:
            # The desk may resolve, replace or split one open correction.
            i = rng.randrange(len(notes))
            count = rng.choice((0, 1, 1, 2))
            name = rng.choice(pool) if count else notes[i].partition(" ")[0]
            notes[i:i + 1] = [f"{name} | {rng.choice(_NOTES)}\n" for _ in range(count)]
            if revision % 3:
                jobs[name] = (jobs[name][0] + 1, *jobs[name][1:])
                changes.append((name, jobs[name]))
        if revision:
            if turnover or revision % 4 == 0:
                papers = _PAPERS if turnover else (rng.choice(_PAPERS),)
                for paper in papers:
                    changes.append((paper, rng.randint(2, 24)))
            if turnover or revision % 3 == 0:
                presses = ("mono", "colour")
                if not turnover:
                    presses = (rng.choice(presses),)
                for press in presses:
                    wait = None if rng.randrange(6) == 0 else rng.randrange(600)
                    changes.append((press, wait))
        frames.append(("".join(notes).encode("ascii"), tuple(changes)))
    return (_JOBS, 6, initial), tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _stream(rng, False), "turnover": _stream(rng, True)}


def _route(name, read):
    version, pages, paper, duplex, needs_colour = read(name)
    sheets = (pages + 1) // 2 if duplex else pages
    if read(paper) < sheets:
        return version, paper, sheets, pages, "hold-stock", None

    station = "colour" if needs_colour or paper == "card" else "mono"
    wait = read(station)
    if station == "mono" and wait is None:
        station = "colour"
        wait = read(station)
    if wait is None:
        station = "hold-press"
    return version, paper, sheets, pages, station, wait


def _card(route):
    version, paper, sheets, pages, station, wait = route
    minutes = None
    if wait is not None:
        run = 30 + 3 * pages if station == "mono" else 60 + 6 * pages
        seconds = wait + run + 2 * (pages - sheets)
        minutes = ((seconds + 299) // 300) * 5
    return version, paper, sheets, station, minutes


def direct(payload):
    (names, k, initial), frames = payload
    words = tuple(name.encode("ascii") for name in names)
    alphabet = b"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_0123456789"
    table = bytes(i if i in alphabet else 32 for i in range(256))
    state = dict(initial)
    read = state.__getitem__
    replies = []
    for document, changes in frames:
        state.update(changes)
        counts = Counter(document.translate(table).split())
        ids = sorted(range(len(names)), key=lambda i: counts[words[i]], reverse=True)
        replies.append(tuple((names[i], _card(_route(names[i], read))) for i in ids[:k]))
    return tuple(replies)


def integrated(engine, payload):
    (names, k, initial), frames = payload
    ranking = engine.words(tuple(name.encode("ascii") for name in names), k)
    dispatch = engine.watch(_route, dict(initial)).then(_card)
    replies = []
    for document, changes in frames:
        selected = tuple(names[i] for i in ranking.apply(document))
        cards = dispatch.apply(selected, dict(changes))
        replies.append(tuple(zip(selected, cards)))
    return tuple(replies)
