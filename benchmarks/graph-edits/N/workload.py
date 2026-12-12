"""Synthetic help-page previews and live departure exports."""

from functools import partial
from html import escape
from random import Random


def _builder(inputs):
    nodes = []

    def add(fn, *parents):
        index = len(inputs) + len(nodes)
        nodes.append((fn, parents))
        return index

    return nodes, add


def _total(*numbers):
    return sum(numbers)


# Help centre. The first twelve cells contain section names. Each article
# then occupies five cells for its heading, three paragraphs and a tip.
SECTIONS = ("Page layout", "Images & captions", "Headers", "Tables", "Footnotes",
            "Charts", "Hyperlinks", "Lists", "Print settings", "Colour",
            "Spelling", "Shortcuts")
ACTIONS = ("Change", "Preview", "Copy", "Reset")


def _clean(text):
    return "" if text is None else " ".join(text.split())


def _link(number, title):
    return f'<a href="/help/{number}">{title}</a>'


def _block(tag, text):
    return f"<{tag}>{escape(text)}</{tag}>" if text else ""


def _words(text):
    return len(text.split())


def _nav(*links):
    return "<nav>" + " · ".join(links) + "</nav>"


def _page(section, title, body, related):
    return (f"<article><header>{section}</header><h1>{title}</h1>"
            f"{body}{related}</article>").encode("utf-8")


def _contents(section, *links):
    return (f"<h2>{section}</h2>" + _nav(*links)).encode("utf-8")


def _manual(seed):
    rng = Random(seed)
    inputs = list(SECTIONS)
    for section in SECTIONS:
        for action in ACTIONS:
            tip = "Use Undo to restore the previous settings." if rng.randrange(2) else None
            inputs.extend((f"{action} {section.lower()}",
                           f"Open the {section} panel in the document editor.",
                           f'Choose "{action}" from the menu.',
                           "Check the preview before closing the panel.", tip))

    frames = [{}]
    for visit, section in enumerate(rng.sample(range(12), 9)):
        start = 12 + 5 * (4 * section + rng.randrange(4))
        intro = f"Select the text first, then open the {SECTIONS[section]} panel."
        title = inputs[start] + " in a shared file"
        tip = None if inputs[start + 4] else "Changes affect other editors too."
        frames.extend([
            {start + 1: intro},
            {start + 1: "  " + intro.replace(" ", "\t") + "\n"},
            {start: title},
            {start + 4: tip},
            {start + 2: 'Open "Options" and choose a preset.',
             start + 3: "For pages < 10 cm wide, check both margins."},
            {start + 2: inputs[start + 2]},
            {section: SECTIONS[section] + " — guide"} if visit % 3 == 0 else {start: title},
            {},
        ])

    nodes, add = _builder(inputs)
    sections = [add(escape, add(_clean, i)) for i in range(12)]
    titles, links, bodies, counts = [], [], [], []
    for article in range(48):
        start = 12 + article * 5
        title = add(escape, add(_clean, start))
        titles.append(title)
        links.append(add(partial(_link, article + 1), title))
        blocks, words = [], []
        for offset, tag in enumerate(("p", "p", "p", "aside"), 1):
            text = add(_clean, start + offset)
            blocks.append(add(partial(_block, tag), text))
            words.append(add(_words, text))
        bodies.append(add(_join, *blocks))
        counts.append(add(_total, *words))

    # References use the linked heading, so reciprocal links need no cycle.
    targets = []
    for i in range(48):
        sibling = (i // 4) * 4 + (i + 1) % 4
        related = add(_nav, links[sibling], links[(i + 4) % 48])
        targets.append(add(_page, sections[i // 4], titles[i], bodies[i], related))
    for i, section in enumerate(sections):
        start = 4 * i
        targets.append(add(_contents, section, *links[start:start + 4]))
        targets.append(add(_total, *counts[start:start + 4]))
    return tuple(inputs), tuple(nodes), tuple(targets), frames


def _join(*parts):
    return "".join(parts)


# Departure exports. A line has a code, a destination and eight services.
STOPS = ("Harbour, East", 'Museum "South"', "Old Quarry", "Café Gardens",
         "Lake Park", "Market Square", "South Pier", "West End", "Hillside", "Mill Lane")


def _field(text):
    text = _clean(text)
    return '"' + text.replace('"', '""') + '"' if ',' in text or '"' in text else text


def _clock(minute):
    return "" if minute is None else f"{minute // 60:02d}:{minute % 60:02d}"


def _forecast(scheduled, delay):
    return None if delay is None else scheduled + delay


def _wait(expected, now):
    return None if expected is None else expected - now


def _upcoming(wait):
    return wait if wait is not None and wait >= 0 else None


def _label(wait):
    if wait is None:
        return "cancelled"
    if wait < 0:
        return "departed"
    return "due" if not wait else f"{wait} min"


def _row(*cells):
    return ",".join(cells) + "\r\n"


def _export(*rows):
    return ("line,destination,platform,scheduled,expected,status\r\n" + "".join(rows)).encode("utf-8")


def _count(*waits):
    return sum(t is not None for t in waits)


def _next(*waits):
    return min((t for t in waits if t is not None), default=None)


def _departures(seed):
    rng = Random(seed)
    inputs, services = [480], []
    for line, stop in enumerate(STOPS):
        inputs.extend((f"C{line + 1:02d}", stop))
        first = 480 + rng.randrange(8)
        for run in range(8):
            services.append(len(inputs))
            inputs.extend((first + 8 * run, rng.randrange(4), f"P{line + 1}"))

    frames = [{}]
    for tick in range(1, 73):
        now = 480 + tick
        edits = {0: now}
        if tick % 6 == 0:
            for s in services:
                if inputs[s] >= now:
                    edits[s + 1] = None if rng.randrange(20) == 0 else rng.randrange(7)
        if tick % 10 == 3:
            future = [s for s in services if inputs[s] > now]
            if future:
                edits[rng.choice(future) + 2] = f"Annex {rng.randint(1, 4)}"
        frames.append(edits)

    nodes, add = _builder(inputs)
    targets, counts, soonest = [], [], []
    for line in range(len(STOPS)):
        start = 1 + 26 * line
        code = add(_field, start)
        destination = add(_field, start + 1)
        rows, waits = [], []
        for s in range(start + 2, start + 26, 3):
            platform = add(_field, s + 2)
            expected = add(_forecast, s, s + 1)
            wait = add(_wait, expected, 0)
            waits.append(add(_upcoming, wait))
            rows.append(add(_row, code, destination, platform,
                            add(_clock, s), add(_clock, expected), add(_label, wait)))
        counts.append(add(_count, *waits))
        soonest.append(add(_next, *waits))
        targets.extend((add(_export, *rows), counts[-1], soonest[-1]))
    targets.extend((0, add(_total, *counts), add(_next, *soonest)))
    return tuple(inputs), tuple(nodes), tuple(targets), frames


def cases(seed: int) -> dict[str, tuple]:
    return {"n-help-preview": _manual(seed), "n-departure-export": _departures(seed)}
