"""Plan label mounting positions from snapshots of a print museum catalogue."""

from operator import add, sub
from random import Random
import re


_LABEL = rb'(?m)^Label title: ([^\r\n]+)\r?\nLabel text: ([^\r\n]+)\r?$'


def label():
    return 'Museum catalogue labels and gallery display clearances'


def inputs(seed):
    rng = Random(seed)
    setup = tuple((board, rng.randint(26, 40), rng.randint(200, 265), rng.randint(5, 7))
                  for board in ('Atrium', 'Stairs', 'Arcade', 'Reading room', 'Annex', 'Loft'))
    size = sum(slots for _, _, _, slots in setup)
    forms = (b'poster', b'programme', b'guide', b'ticket', b'leaflet', b'booklet')
    subjects = (b'Garden festival', b'Winter concert', b'Harbour crossing',
                b'Summer fair', b'Railway excursion', b'Workshop exhibition')
    features = (b'An outer border frames the title.', b'The date runs along the top.',
                b'A small emblem sits below the title.', b'The lettering follows an arc.')
    notes = (b'Look for the tiny imprint along the lower edge.',
             b'The reverse shows a trial print in a second colour.',
             b'Two passes through the press produced the overlapping colours.',
             b'A fold through the centre divides the design into equal halves.')

    def exhibit():
        return rng.randrange(1000000, 10000000), rng.choice(subjects), rng.choice(forms)

    def export(item):
        number, subject, form = item
        end = rng.choice((b'\n', b'\r\n'))
        rows = [b'Accession: P-%d' % number, b'Format: ' + form, b'Subject: ' + subject]
        if rng.randrange(12):
            title = subject + b' ' + form
            copy = rng.choice(features)
            if rng.randrange(4):
                copy += b' ' + rng.choice(notes)
            rows.extend((b'Label title: ' + title, b'Label text: ' + copy))
        rows.append(b'Mount: ' + rng.choice((b'corners', b'window mat', b'sleeve')))
        return end.join(rows) + end

    def stream(turnover):
        exhibits = [exhibit() for _ in range(size)]
        records = [export(item) for item in exhibits]
        frames = [tuple(records)]
        for _ in range(19):
            count = rng.randint(size // 2, size) if turnover else rng.randint(1, 3)
            for i in rng.sample(range(size), count):
                if turnover:
                    exhibits[i] = exhibit()
                records[i] = export(exhibits[i])
            frames.append(tuple(records))
        return setup, tuple(frames)

    return {'local': stream(False), 'turnover': stream(True)}


def _lines(text, columns):
    """Greedy wrapping of single-spaced words fitting a monospaced line."""
    if not text:
        return 0
    count = 1
    left = columns
    for word in text.split():
        if len(word) > left:
            count += 1
            left = columns
        left -= len(word) + 1
    return count


def _height(heading_lines, caption_lines):
    return 6 + 7 * heading_lines + 5 * caption_lines if heading_lines else 0


def _mount(top, height):
    return top if height else None


def direct(payload):
    setup, frames = payload
    find = re.compile(_LABEL).search
    replies = []
    for frame in frames:
        docs = iter(frame)
        boards = []
        for board, columns, limit, slots in setup:
            top = 0
            offsets = []
            for _ in range(slots):
                match = find(next(docs))
                if match is None:
                    offsets.append(None)
                    continue
                offsets.append(top)
                title, body = match.groups()
                top += _height(_lines(title, columns), _lines(body, columns))
            boards.append((board, tuple(offsets), limit - top))
        replies.append(tuple(boards))
    return tuple(replies)


def _fields(row):
    return row[0].values[1:] if row else (b'', b'')


def _boards(setup, flat):
    boards = []
    start = 0
    for board, _, _, slots in setup:
        end = start + slots
        boards.append((board, flat[start:end], flat[end]))
        start = end + 1
    return tuple(boards)


def integrated(engine, payload):
    setup, frames = payload
    search = engine.search(_LABEL)
    graph = engine.graph()
    batches = iter(frames)
    previous = search.apply(next(batches))
    handles = []
    outputs = []
    zero = graph.input(0)
    for _, columns, limit, slots in setup:
        width = graph.input(columns)
        top = zero
        for _ in range(slots):
            title, body = _fields(previous[len(handles)])
            heading = graph.input(title)
            caption = graph.input(body)
            handles.append((heading, caption))
            title_lines = graph.call(_lines, heading, width)
            body_lines = graph.call(_lines, caption, width)
            height = graph.call(_height, title_lines, body_lines)
            outputs.append(graph.call(_mount, top, height))
            top = graph.call(add, top, height)
        outputs.append(graph.call(sub, graph.input(limit), top))

    plan = graph.compile(*outputs)
    results = [_boards(setup, plan.apply({}))]
    for frame in batches:
        current = search.apply(frame)
        edits = {}
        for i, row in enumerate(current):
            if row != previous[i]:
                heading, caption = handles[i]
                edits[heading], edits[caption] = _fields(row)
        results.append(_boards(setup, plan.apply(edits)))
        previous = current
    return tuple(results)
