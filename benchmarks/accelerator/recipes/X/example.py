"""Pick scene changes for four extra drills at the next technical rehearsal."""

import re
from random import Random


_PATTERN = (r"^Change ([A-Z][0-9]{2}) target ([1-9][0-9]{0,2})s runs "
            r"([1-9][0-9]{0,2})/([1-9][0-9]{0,2})/([1-9][0-9]{0,2})s$")
_SLOTS = 4


def label():
    return "Theatre rehearsal priorities from scene change logs"


def _overrun(captures):
    target, a, b, c = captures
    return sorted((int(a), int(b), int(c)))[1] - int(target)


def _band(seconds):
    return (seconds + 4) // 5


def direct(payload):
    pattern = re.compile(_PATTERN, re.MULTILINE)
    replies = []
    for sheets in payload:
        rows = [(sheet, match) for sheet, text in enumerate(sheets)
                for match in pattern.finditer(text)]
        rows.sort(key=lambda row: _band(_overrun(row[1].group(2, 3, 4, 5))), reverse=True)
        replies.append(tuple((sheet, match.span(), match[1])
                             for sheet, match in rows[:_SLOTS]))
    return tuple(replies)


def integrated(engine, payload):
    search = engine.search(_PATTERN, re.MULTILINE)
    drills = engine.map(_overrun).then(_band).top(_SLOTS)
    replies = []
    for sheets in payload:
        rows = [(sheet, hit) for sheet, hits in enumerate(search.apply(sheets))
                for hit in hits]
        positions = drills.apply(tuple(hit.values[2:] for _, hit in rows))
        replies.append(tuple((sheet, hit.spans[0], hit.values[1])
                             for sheet, hit in map(rows.__getitem__, positions)))
    return tuple(replies)


def inputs(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    actions = (
        "Exchange the kitchen table for the garden bench.",
        "Replace the painted forest with the city square.",
        "Bring the library shelves on for the next scene.",
        "Clear the market stalls and set out the train seats.",
        "Swap the station clock for the moonlit window.",
        "Return the desk and chair to the study.",
        "Open the folding screen to reveal the courtyard.",
        "Set the cafe chairs for the final conversation.",
        "Strike the cafe and restore the bare stage.",
        "Bring on the long counter for the parcel shop.",
    )
    notes = (
        "Call the change on the final word of the scene.",
        "Wait for the curtain before the next entrance.",
        "Begin the transition after the last bow.",
        "Check the revised entrance cue in the prompt book.",
    )

    def takes(target):
        typical = target + pick(26) - 9
        return tuple(typical + pick(13) - 6 for _ in range(3))

    def render(letter, records):
        lines = [f"Studio piece {letter} - technical rehearsal", ""]
        for i, (action, target, runs, note) in enumerate(records, 1):
            a, b, c = runs
            lines.extend((action, f"Change {letter}{i:02d} target {target}s runs {a}/{b}/{c}s",
                          note, ""))
        return "\n".join(lines)

    # Five short plays in one programme. Each keeps a separate rehearsal log.
    plan = []
    for _ in range(5):
        pool = list(actions)
        cues = []
        for _ in range(7 + pick(4)):
            cues.append((pool.pop(pick(len(pool))), 20 + 5 * pick(11)))
        plan.append(cues)

    def rehearsal():
        return [[(action, target, takes(target), notes[pick(len(notes))])
                 for action, target in cues] for cues in plan]

    def snapshot(logs):
        return tuple(render(letter, records) for letter, records in zip("ABCDE", logs))

    logs = rehearsal()
    local = [snapshot(logs)]
    for revision in range(1, 20):
        records = logs[pick(len(logs))]
        i = pick(len(records))
        action, target, runs, note = records[i]
        if revision % 4:
            runs = takes(target)
        else:
            note = notes[(notes.index(note) + 1 + pick(len(notes) - 1)) % len(notes)]
        records[i] = (action, target, runs, note)
        local.append(snapshot(logs))

    turnover = tuple(snapshot(rehearsal()) for _ in range(20))
    return {"local": tuple(local), "turnover": turnover}
