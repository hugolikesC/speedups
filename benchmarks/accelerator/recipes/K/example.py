"""Build a proof queue with page links into the visible production notes."""

import re
from random import Random


_PAGES = r"(?i)\bpp?\. *([1-9][0-9]{0,3})(?: *[-–] *([1-9][0-9]{0,3}))?\b"

_NOTES = (
    ("proof", "Check the heading on p. {a} against p.{c}."),
    ("proof", "Reduce space above the caption on  p.  {a}."),
    ("proof", "Use the revised cover artwork."),
    ("press", "Inspect the fold on pp. {a}–{b}."),
    ("press", "Check ink coverage on PP. {a} - {c}."),
    ("press", "Compare p.{a} with the sample sheet."),
    ("press", "Keep the grain parallel to the spine."),
    ("press", "Check registration on pp. {a}-{b} and p. {c}."),
)


def label():
    return "Print shop proof queue with page links"


def _select(job, read):
    board = read("board")
    revision = read(f"{board}_{job}")
    if revision is None:
        return None
    return board, revision, read(f"{job}_v{revision}")


def _open_notes(selected):
    if selected is None:
        return None
    board, revision, (pages, paper, notes) = selected
    visible = tuple(" ".join(text.split()) for scope, done, text in notes
                    if not done and (board == "review" or scope == "press"))
    return revision, pages, paper, visible


def _render(record):
    if record is None:
        return "Awaiting approval"
    revision, pages, paper, notes = record
    heading = f"v{revision} | {pages} pages | {paper}"
    if not notes:
        return heading + "\nNo open notes"
    return heading + "\n• " + "\n• ".join(notes)


def _link(span, first, last):
    page = int(first)
    return span[0], span[1], page, page if last is None else int(last)


def direct(payload):
    initial, frames = payload
    state = dict(initial)
    read = state.__getitem__
    find = re.compile(_PAGES).finditer
    answers = []
    for edits, queue in frames:
        state.update(edits)
        rows = []
        for job in queue:
            summary = _render(_open_notes(_select(job, read)))
            links = tuple(_link(m.span(), m[1], m[2]) for m in find(summary))
            rows.append((job, summary, links))
        answers.append(tuple(rows))
    return tuple(answers)


def integrated(engine, payload):
    initial, frames = payload
    cards = engine.watch(_select, dict(initial)).then(_open_notes).then(_render)
    citations = engine.search(_PAGES)
    answers = []
    for edits, queue in frames:
        summaries = cards.apply(queue, dict(edits))
        matches = citations.apply(summaries)
        rows = []
        for job, summary, hits in zip(queue, summaries, matches):
            links = tuple(_link(h.spans[0], h.values[1], h.values[2]) for h in hits)
            rows.append((job, summary, links))
        answers.append(tuple(rows))
    return tuple(answers)


def _proof(rng, pages, paper):
    notes = []
    for _ in range(rng.randint(2, 5)):
        scope, template = rng.choice(_NOTES)
        start = rng.randint(1, pages - 3)
        text = template.format(a=start, b=start + 1, c=start + 3)
        notes.append((scope, rng.randrange(5) == 0, text))
    return pages, paper, tuple(notes)


def _edit(rng, state, changes, job, board, turnover):
    latest = state[f"review_{job}"]
    approved = state[f"press_{job}"]
    selected = state[f"{board}_{job}"]
    action = rng.randrange(4)
    if not turnover and action == 0 and latest != approved:
        changes[f"press_{job}"] = latest
    elif not turnover and action in (1, 2) and selected is not None:
        # Complete or reopen a mark without replacing the artwork.
        key = f"{job}_v{selected}"
        pages, paper, notes = state[key]
        i = rng.randrange(len(notes))
        scope, done, text = notes[i]
        updated = notes[:i] + ((scope, not done, text),) + notes[i + 1:]
        changes[key] = pages, paper, updated
    else:
        pages, paper, _ = state[f"{job}_v{latest}"]
        revision = latest + 1
        changes[f"{job}_v{revision}"] = _proof(rng, pages, paper)
        changes[f"review_{job}"] = revision
        if turnover and board == "press":
            changes[f"press_{job}"] = revision


def _stream(rng, turnover):
    jobs = tuple(f"J{i:03d}" for i in range(1, 37))
    state = {"board": "review"}
    for job in jobs:
        pages = rng.choice((8, 12, 16, 24, 32, 48))
        paper = rng.choice(("Silk 150 gsm", "Uncoated 100 gsm", "Gloss 170 gsm"))
        latest = rng.randint(1, 3)
        state[f"review_{job}"] = latest
        state[f"press_{job}"] = rng.randint(1, latest) if rng.randrange(4) else None
        for revision in range(1, latest + 1):
            state[f"{job}_v{revision}"] = _proof(rng, pages, paper)
    initial = tuple(state.items())
    queue = tuple(rng.sample(jobs, 26))
    frames = []
    for step in range(24):
        changes = {}
        if step in (8, 16):
            changes["board"] = "press" if step == 8 else "review"
        if step:
            if turnover:
                queue = tuple(rng.sample(jobs, 26))
            elif step % 5 == 0:
                priority = rng.choice([job for job in jobs if job not in queue])
                queue = (priority,) + queue[:-1]
            board = changes.get("board", state["board"])
            count = rng.randint(10, 16) if turnover else rng.randint(1, 2)
            for job in rng.sample(queue, count):
                _edit(rng, state, changes, job, board, turnover)
        state.update(changes)
        frames.append((tuple(changes.items()), queue))
    return initial, tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _stream(rng, False), "turnover": _stream(rng, True)}
