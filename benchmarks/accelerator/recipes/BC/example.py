"""Proof garden exhibit signs and mark gate references for the printer."""

import random
import re
from textwrap import wrap


_GATE = r"\bGate[ \n]([A-Z])\b"


def label():
    return "Garden exhibit layout and gate highlights for printed signs"


def _board(rng):
    gate = rng.choice("ABCDEF")
    route = rng.choice((
        f"Take the arcade from Gate {gate}.",
        f"Follow the lake path from Gate {gate}.",
        f"Enter by Gate {gate} beside the fountain.",
        "Use the terrace steps by the pond.",
    ))
    return rng.choice((24, 28, 32, 36)), rng.randint(3, 5), route


def _caption(rng):
    return rng.choice((
        "Part of the lantern trail.",
        "Look for the matching mosaic.",
        "View the display from both sides.",
        "Inspired by the old glasshouse.",
        f"See the companion piece at Gate {rng.choice('ABCDEF')}.",
    ))


def _frames(rng, titles, bays, turnover):
    placement = list(bays)
    frames = []
    for step in range(16):
        # Review a new print queue when the exhibit plan is redrawn.
        if turnover or step % 4 == 0:
            queue = rng.sample(titles, rng.randint(56, len(titles)))
            queue.extend(rng.sample(queue, 4))  # Extra copies for two-sided displays.
        edits = []
        if step:
            if turnover:
                rng.shuffle(placement)
                edits.extend(zip(titles, placement))
            else:
                a, b = rng.sample(range(len(titles)), 2)
                placement[a], placement[b] = placement[b], placement[a]
                edits.extend(((titles[a], placement[a]), (titles[b], placement[b])))
            if step % 3 == 0:
                edits.append((rng.choice(bays), _board(rng)))
            if step % 4 == 0:
                edits.append(("note/" + rng.choice(titles), _caption(rng)))
        frames.append((tuple(queue), tuple(edits)))
    return tuple(frames)


def inputs(seed):
    rng = random.Random(seed)
    motifs = ("Fern", "Iris", "Lily", "Reed", "Palm", "Moss", "Rose", "Maple", "Poppy", "Cedar")
    forms = ("Arch", "Tower", "Ring", "Drift", "Crown", "Spiral", "Wheel", "Wall")
    titles = tuple(f"{motif} {form}" for motif in motifs for form in forms)
    bays = [f"Bay {i:02d}" for i in range(1, len(titles) + 1)]
    rng.shuffle(bays)
    setup = (tuple(zip(titles, bays))
             + tuple((bay, _board(rng)) for bay in bays)
             + tuple(("note/" + title, _caption(rng)) for title in titles))
    return {
        "local": (setup, _frames(rng, titles, bays, False)),
        "turnover": (setup, _frames(rng, titles, bays, True)),
    }


def _select(title, read):
    bay = read(title)
    return title, bay, read(bay), read("note/" + title)


def _fit(selection):
    title, bay, (columns, rows, route), caption = selection
    lines = wrap(route, columns)
    free = rows - 1 - len(lines)  # Reserve one heading and all directions.
    if free > 0:
        note = wrap(caption, columns)
        if len(note) <= free:
            lines = note + lines
    return title, bay, tuple(lines)


def _render(layout):
    title, bay, lines = layout
    return f"{bay} | {title.upper()}\n" + "\n".join(lines)


def direct(payload):
    setup, frames = payload
    fields = dict(setup)
    find = re.compile(_GATE).finditer
    answers = []
    for queue, edits in frames:
        fields.update(edits)
        frame = []
        for title in queue:
            bay = fields[title]
            selection = title, bay, fields[bay], fields["note/" + title]
            proof = _render(_fit(selection))
            marks = tuple((m[1], m.span()) for m in find(proof))
            frame.append((proof, marks))
        answers.append(tuple(frame))
    return tuple(answers)


def integrated(engine, payload):
    setup, frames = payload
    signs = engine.watch(_select, dict(setup)).then(_fit).then(_render)
    gates = engine.search(_GATE)
    answers = []
    for queue, edits in frames:
        proofs = signs.apply(queue, dict(edits))
        matches = gates.apply(proofs)
        answers.append(tuple(
            (proof, tuple((hit.values[1], hit.spans[0]) for hit in row))
            for proof, row in zip(proofs, matches, strict=True)
        ))
    return tuple(answers)
