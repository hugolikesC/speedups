"""Prepare render tickets and separate requests carrying open review holds."""

import re
from random import Random


_HOLD = r'\bHOLD\[([A-Z]{2,5}-[0-9]{3})\]'
_COMMENTS = ('Edges checked.', 'Keep the long shadows.', 'Soften the café sign.',
             'Check the pan.', 'Match the evening palette.', 'No change.',
             'Review the reflections.', 'Retain the dry brush texture.')
_TEAMS = ('FX', 'COMP', 'ART', 'INK', 'PAINT')


def label():
    return 'Animation render queue and review holds'


def _resolve(request, read):
    slot, mode = request
    revision = read(slot)
    first, last, layer, shot_note = read(revision)
    version, layer_note = read(layer)
    return revision, mode, first, last, layer, version, shot_note, layer_note


def _plan(shot):
    revision, mode, first, last, layer, version, shot_note, layer_note = shot
    if mode == 'proxy':
        step = 4
        last -= (last - first) % step
    else:
        step = 1
        first, last = max(0, first - 4), last + 4
    count = (last - first) // step + 1
    return revision, mode, first, last, step, count, layer, version, shot_note, layer_note


def _ticket(plan):
    revision, mode, first, last, step, count, layer, version, shot_note, layer_note = plan
    return (f'{revision} {mode} {first}-{last}/{step} ({count}f) {layer}.v{version}\n'
            f'{shot_note}\n{layer_note}')


def direct(payload):
    initial, frames = payload
    fields = dict(initial)
    read = fields.__getitem__
    scan = re.compile(_HOLD).finditer
    output = []
    for edits, requests in frames:
        fields.update(edits)
        ready, waiting = [], []
        for index, request in enumerate(requests):
            text = _ticket(_plan(_resolve(request, read)))
            marks = tuple((m[1], m.start(), m.end()) for m in scan(text))
            (waiting if marks else ready).append((index, text, marks))
        output.append((tuple(ready), tuple(waiting)))
    return tuple(output)


def integrated(engine, payload):
    initial, frames = payload
    tickets = engine.watch(_resolve, dict(initial)).then(_plan).then(_ticket)
    search = engine.search(_HOLD)
    output = []
    for edits, requests in frames:
        texts = tickets.apply(requests, dict(edits))
        matches = search.apply(texts)
        ready, waiting = [], []
        for index, (text, hits) in enumerate(zip(texts, matches)):
            marks = tuple((hit.values[1], *hit.spans[0]) for hit in hits)
            (waiting if marks else ready).append((index, text, marks))
        output.append((tuple(ready), tuple(waiting)))
    return tuple(output)


def _session(pick, turnover):
    def note():
        comment = _COMMENTS[pick(len(_COMMENTS))]
        if pick(4) == 0:
            team = _TEAMS[pick(len(_TEAMS))]
            comment += f' HOLD[{team}-{pick(1000):03d}]'
        return comment

    def reel(number):
        fields = []
        for shot in range(24):
            base = f'R{number:02d}-S{shot:02d}'
            early, latest = base + '.v1', base + '.v2'
            layer = f'BG{pick(6)}'
            first = 100 + pick(24)
            last = first + 47 + pick(145)
            fields.append((early, (first, last, layer, note())))
            fields.append((latest, (first, last + pick(17) - 8, layer, note())))
            fields.append((f'work{shot}', latest))
            fields.append((f'cut{shot}', early if pick(2) else latest))
        return fields

    def queue():
        # Combine the animation team's proxies and editorial cut requests.
        jobs = [(f'work{i}', 'proxy') for i in range(24)]
        jobs.extend((f'cut{i}', 'full' if pick(2) else 'proxy') for i in range(0, 24, 2))
        offset = pick(len(jobs))
        return tuple(jobs[offset:] + jobs[:offset])

    layers = [(f'BG{i}', (1 + pick(8), note())) for i in range(6)]
    initial = tuple(layers + reel(1))
    state = dict(initial)
    jobs = queue()
    frames = []
    for tick in range(16):
        edits = []
        if tick and turnover:
            # Incoming reels reuse desk slots but point to newly supplied takes.
            edits = reel(tick + 1)
            jobs = queue()
        elif tick and tick % 4 == 1:
            shot = 2 * pick(12)
            edits.append((f'cut{shot}', state[f'work{shot}']))
        elif tick and tick % 4 == 2:
            revision = state[f'work{pick(24)}']
            first, last, layer, _ = state[revision]
            edits.append((revision, (first, last + pick(5), layer, note())))
        elif tick and tick % 4 == 0:
            jobs = queue()

        if tick and (turnover or tick % 4 == 3):
            layer = f'BG{pick(6)}'
            edits.append((layer, (state[layer][0] + 1, note())))
        state.update(edits)
        frames.append((tuple(edits), jobs))
    return initial, tuple(frames)


def inputs(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    return {'local': _session(pick, False), 'turnover': _session(pick, True)}
