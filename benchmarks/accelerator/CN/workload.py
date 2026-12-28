"""Repaint opacity samples from strokes linked to editable brush presets."""

from operator import itemgetter
from random import Random


_DEN = 255 ** 3 * 63 ** 2
_HALF = _DEN // 2


def label():
    return "Layered drawing brush opacity previews"


def score(item, read):
    layer = item >> 9
    solo = read("solo")
    if solo != -1 and solo != layer:
        return 0
    if not read(f"show_{layer}"):
        return 0
    folder = read(f"folder_{layer // 4}")
    if not folder:
        return 0
    gain = folder * read(f"opacity_{layer}")
    if not gain:
        return 0
    gain *= read(f"mask_{layer}") if read(f"masked_{layer}") else 255
    if not gain:
        return 0
    tool = (item >> 6) & 7
    gain *= read(f"flow_{tool}")
    if not gain:
        return 0
    curve = read(f"curve_{tool}")
    if curve == 0:
        return gain * 3969
    p = item & 63
    if curve == 2:
        p = (p * p + 31) // 63
    elif curve == 3:
        p = 63 - ((63 - p) ** 2 + 31) // 63
    minimum = read(f"floor_{tool}")
    return gain * (minimum * 63 + (63 - minimum) * p)


def post(value):
    """Round the fixed-point opacity to an eight-bit preview alpha."""
    return (value + _HALF) // _DEN


def _initial(draw):
    fields = [("solo", -1)]
    for folder in range(4):
        fields.append((f"folder_{folder}", 175 + draw(81)))
    for layer in range(16):
        fields.extend(((f"show_{layer}", int(draw(8) != 0)),
                       (f"opacity_{layer}", 90 + draw(166)),
                       (f"masked_{layer}", int(draw(3) == 0)),
                       (f"mask_{layer}", 32 + draw(224))))
    for tool in range(8):
        fields.extend(((f"flow_{tool}", 80 + draw(176)),
                       (f"curve_{tool}", tool % 4),
                       (f"floor_{tool}", draw(20))))
    return tuple(fields)


def _stroke(draw, layer, tool, length):
    base = (layer * 8 + tool) * 64
    pressure = 14 + draw(36)
    samples = []
    for j in range(length):
        pressure = min(63, max(1, pressure + draw(13) - 6))
        taper = 9 * min(j + 1, length - j)
        samples.append(base + min(pressure, taper))
    return tuple(samples)


def _ordinary(draw):
    initial = _initial(draw)
    frames = []
    for _ in range(4):
        # A selection stays on screen through slider adjustments and soloing.
        layer, tool = draw(16), draw(8)
        other = (layer + 1 + draw(15)) % 16
        alternate = (tool + 1 + draw(7)) % 8
        selection = (_stroke(draw, layer, tool, 38 + draw(26))
                     + _stroke(draw, other, alternate, 30 + draw(24))
                     + _stroke(draw, layer, tool, 35 + draw(23)))
        for changes in (
            (("solo", -1), (f"show_{layer}", 1), (f"show_{other}", 1),
             (f"masked_{layer}", 0)),
            ((f"opacity_{layer}", 40 + draw(61)),),
            ((f"opacity_{layer}", 160 + draw(96)),),
            (),
            (("solo", layer),),
            ((f"flow_{alternate}", 64 + draw(192)), (f"mask_{other}", draw(256))),
            (("solo", -1),),
        ):
            frames.append((changes, selection))

        # Panning across unrelated stroke clusters briefly changes the work.
        for _ in range(2 + draw(3)):
            samples = []
            for _ in range(5 + draw(4)):
                samples.extend(_stroke(draw, draw(16), draw(8), 12 + draw(17)))
            changes = ((f"curve_{draw(8)}", draw(4)), (f"masked_{draw(16)}", draw(2)))
            frames.append((changes, tuple(samples)))
    return initial, tuple(frames)


def _adverse(draw):
    initial = _initial(draw)
    frames = []
    for _ in range(38):
        # Contact sheet previews span short strokes from many layers.
        samples = []
        for _ in range(10 + draw(7)):
            samples.extend(_stroke(draw, draw(16), draw(8), 7 + draw(8)))
        tool, layer = draw(8), draw(16)
        changes = ((f"flow_{tool}", 1 + draw(255)), (f"curve_{tool}", draw(4)),
                   (f"floor_{tool}", draw(32)), (f"show_{layer}", 1),
                   (f"opacity_{layer}", 32 + draw(224)), (f"masked_{layer}", draw(2)),
                   (f"mask_{layer}", draw(256)), (f"folder_{draw(4)}", 20 + draw(236)))
        frames.append((changes, tuple(samples)))
    return initial, tuple(frames)


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    return {"ordinary": _ordinary(draw), "adverse": _adverse(draw)}


def _transform(fields, pair):
    """Canonical constant or affine function of a pressure curve."""
    layer, tool = divmod(pair, 8)
    solo = fields["solo"]
    if (solo != -1 and solo != layer) or not fields[f"show_{layer}"]:
        return 0, 0, 0
    gain = fields[f"folder_{layer // 4}"] * fields[f"opacity_{layer}"]
    gain *= fields[f"mask_{layer}"] if fields[f"masked_{layer}"] else 255
    gain *= fields[f"flow_{tool}"]
    curve = fields[f"curve_{tool}"]
    low = fields[f"floor_{tool}"] if curve else 63
    if not gain or low == 63:
        return 0, post(gain * 3969), 0
    offset = _HALF + gain * low * 63
    scale = gain * (63 - low)
    bottom = offset // _DEN
    if bottom == (offset + scale * 63) // _DEN:
        return 0, bottom, 0
    return curve, offset, scale


class _Preview:
    """One ordered selection, with one stored alpha per distinct sample."""

    __slots__ = ("values", "groups", "collect", "reply")

    def __init__(self, items):
        self.values = dict.fromkeys(items)
        groups = {}
        for item in self.values:
            groups.setdefault(item >> 6, []).append(item)
        self.groups = [(pair, members, None) for pair, members in groups.items()]
        self.collect = itemgetter(*items)
        self.reply = None

    def render(self, fields, curves):
        values = self.values
        changed = False
        for j, (pair, members, previous) in enumerate(self.groups):
            signature = _transform(fields, pair)
            if signature == previous:
                continue
            self.groups[j] = pair, members, signature
            curve, offset, scale = signature
            if curve == 0:
                for item in members:
                    values[item] = offset
                changed = True
            else:
                response = curves[curve]
                for item in members:
                    alpha = (offset + scale * response[item & 63]) // _DEN
                    if values[item] != alpha:
                        values[item] = alpha
                        changed = True
        if changed:
            self.reply = self.collect(values)
        return self.reply


def special(payload):
    initial, frames = payload
    fields = dict(initial)
    square = bytes((p * p + 31) // 63 for p in range(64))
    curves = (None, bytes(range(64)), square, bytes(63 - x for x in reversed(square)))
    selections = {}
    output = []
    previous = None
    for changes, items in frames:
        if not changes and previous == items:
            output.append(output[-1])
            continue
        fields.update(changes)
        preview = selections.get(items)
        if preview is None:
            preview = selections[items] = _Preview(items)
        output.append(preview.render(fields, curves))
        previous = items
    return tuple(output)
