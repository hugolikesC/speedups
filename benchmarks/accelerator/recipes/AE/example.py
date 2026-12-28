"""Recalculate stage-ready and release times from complete rehearsal sheets."""

from operator import add
from random import Random


_TITLES = ("Opening the gates", "The early market", "A missing cart",
           "The auction", "First rain", "Under the awning", "The long queue",
           "An unexpected delivery", "Last orders", "Closing the gates")
_CODES = b"TFMDPAR"
_TASKS = (
    ("M", "Mark the main entrances with tape", 12, 15),
    ("M", "Mark furniture positions on the floor", 10, 19),
    ("D", "Wheel the platform to the new marks", 18, 45),
    ("D", "Turn the backdrop and park the screens", 22, 35),
    ("P", "Set out hand props at the wings", 15, 40),
    ("P", "Check the preset against the prop list", 12, 34),
    ("A", "Opening entrance and first exchange", 45, 95),
    ("A", "Main action through the next entrance", 60, 135),
    ("A", "Final exchange and exit to the wings", 35, 70),
    ("R", "Restore starting positions between takes", 12, 42),
)


def label():
    return "Theatre rehearsal calls and scene changes"


def _plan(draw):
    scenes = []
    for title in _TITLES:
        lines = [("T", (0, 1, 1, 2, 2, 3)[draw(6)], title),
                 ("F", draw(2), "Use full scenery instead of tape marks")]
        lines.extend((code, low + draw(span), note) for code, note, low, span in _TASKS)
        scenes.append(lines)
    return scenes


def _export(call, scenes):
    lines = [f"Call {call}"]
    for slot, cues in enumerate(scenes, 1):
        for code, amount, note in cues:
            lines.append(f"{slot:02d} {code} {amount:04d} {note}")
    return ("\n".join(lines) + "\n").encode("ascii")


def _session(draw, turnover):
    snapshots = []
    for turn in range(20):
        if not turn or turnover:
            call = (36 + draw(17)) * 900
            scenes = _plan(draw)
        else:
            cues = scenes[draw(len(scenes))]
            index = 2 + draw(len(cues) - 2)
            if turn % 7 == 0:
                index = 0
            elif turn % 5 == 0:
                index = 1
            code, value, text = cues[index]
            if code == "T":
                value = (value + 1) % 4
            elif code == "F":
                value = 1 - value
            elif turn % 6 == 0:
                text += " (confirmed)"
            else:
                value = max(1, value + draw(31) - 12)
            cues[index] = code, value, text
        snapshots.append(_export(call, scenes))
    return _TITLES, tuple(snapshots)


def inputs(seed):
    rng = Random(seed)

    def draw(limit):
        return int(rng.random() * limit)

    return {"local": _session(draw, False), "turnover": _session(draw, True)}


def _column(line):
    return 7 * (int(line[:2]) - 1) + _CODES.index(line[3])


def _totals(lines, size):
    values = [0] * size
    for line in lines:
        values[_column(line)] += int(line[5:9])
    return tuple(values)


def direct(payload):
    titles, snapshots = payload
    size = 7 * len(titles)
    output = []
    for data in snapshots:
        records = data.split(b"\n")
        cursor = int(records[0][5:])
        values = _totals(records[1:-1], size)
        calls = []
        for i, title in enumerate(titles):
            takes, full, marks, deck, props, action, reset = values[7*i:7*i+7]
            start = None
            if takes:
                start = cursor + (max(deck, props) if full else marks)
                cursor = start + action * takes + reset * (takes - 1)
            calls.append((title, start, cursor))
        output.append(tuple(calls))
    return tuple(output)


def _scan(data, size):
    # Keep the incomplete lines at either end. None means no LF was seen.
    parts = data.split(b"\n")
    if len(parts) == 1:
        return data, (), None
    return parts[0], _totals(parts[1:-1], size), parts[-1]


def _merge(left, right):
    head, a, tail = left
    first, b, last = right
    if tail is None:
        return head + first, b, last
    if last is None:
        return head, a, tail + first
    # Exactly one new record is enclosed by newlines at this join.
    line = tail + first
    values = list(map(add, a, b))
    values[_column(line)] += int(line[5:9])
    return head, tuple(values), last


def _time(q, read, ask):
    # Two questions per scene, first the acting start, then the release.
    base = 1 + 7 * (q // 2)
    takes = read(base)
    if q % 2:
        if not takes:
            return ask(q - 2) if q > 1 else read(0)
        finish = ask(q - 1) + takes * read(base + 5)
        if takes > 1:
            finish += (takes - 1) * read(base + 6)
        return finish
    if not takes:
        return None
    previous = ask(q - 1) if q else read(0)
    if read(base + 1):
        return previous + max(read(base + 3), read(base + 4))
    return previous + read(base + 2)


def integrated(engine, payload):
    titles, snapshots = payload
    size = 7 * len(titles)
    sheets = engine.documents(lambda data: _scan(data, size), _merge)
    questions = tuple(range(2 * len(titles)))
    previous = None
    output = []
    for data in snapshots:
        header, totals, _ = sheets.apply(data)
        current = (int(header[5:]),) + totals
        if previous is None:
            schedule = engine.queries(current, len(questions), _time)
            edits = {}
        else:
            edits = {i: value for i, value in enumerate(current) if previous[i] != value}
        times = schedule.apply(edits, questions)
        output.append(tuple(zip(titles, times[::2], times[1::2])))
        previous = current
    return tuple(output)
