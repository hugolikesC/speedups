"""Choose brush replay jobs for the next canvas preview."""

from heapq import heappush, heapreplace
from random import Random


_OPACITY = ("opacity_0", "opacity_1", "opacity_2", "opacity_3",
            "opacity_4", "opacity_5", "opacity_6", "opacity_7",
            "opacity_8", "opacity_9", "opacity_10", "opacity_11",
            "opacity_12", "opacity_13", "opacity_14", "opacity_15")
_PARENT = ("parent_0", "parent_1", "parent_2", "parent_3",
           "parent_4", "parent_5", "parent_6", "parent_7",
           "parent_8", "parent_9", "parent_10", "parent_11",
           "parent_12", "parent_13", "parent_14", "parent_15")
_GROUP = ("group_0", "group_1", "group_2", "group_3")
_FLOW = ("flow_0", "flow_1", "flow_2", "flow_3", "flow_4", "flow_5", "flow_6", "flow_7")
_STRIP = 256 * 255
_BUDGET = 8


def label():
    return "Drawing layer preview priorities"


def k():
    return _BUDGET


def score(item, read):
    # High bits select a layer and a brush. The low word encodes 1..65536 pixels.
    layer = item >> 19
    alpha = read(_OPACITY[layer])
    if not alpha:
        return 0
    parent = read(_PARENT[layer])
    if parent != -1:
        alpha = (alpha * read(_GROUP[parent]) + 127) // 255
        if not alpha:
            return 0
    brush = (item >> 16) & 7
    gain = (alpha * read(_FLOW[brush]) + 127) // 255
    return gain * ((item & 65535) + 1)


def post(value):
    """Round visible area up to equivalent full-width opaque strips."""
    return (value + _STRIP - 1) // _STRIP


def _update(settings, previous, old_flows, gains):
    """Repair the union of changed layer rows and brush columns."""
    flows = tuple(settings[name] for name in _FLOW)
    changed = tuple(j for j, flow in enumerate(flows) if flow != old_flows[j])
    for layer, key in enumerate(_OPACITY):
        alpha = settings[key]
        parent = settings[_PARENT[layer]]
        if parent != -1:
            alpha = (alpha * settings[_GROUP[parent]] + 127) // 255
        begin = layer << 3
        if alpha != previous[layer]:
            previous[layer] = alpha
            gains[begin:begin + 8] = [(alpha * f + 127) // 255 for f in flows]
        else:
            for j in changed:
                gains[begin + j] = (alpha * flows[j] + 127) // 255
    return flows


def _select(items, gains):
    best = []
    cutoff = -1
    for pos, item in enumerate(items):
        value = gains[item >> 16] * ((item & 65535) + 1)
        # A later position loses an equal band. Test raw area before dividing.
        if value <= cutoff:
            continue
        entry = (post(value), -pos)
        if len(best) < _BUDGET:
            heappush(best, entry)
            if len(best) < _BUDGET:
                continue
        else:
            heapreplace(best, entry)
        cutoff = best[0][0] * _STRIP
        if cutoff == 65536 * 255:
            break
    return tuple(-entry[1] for entry in sorted(best, reverse=True))


def special(payload):
    initial, frames = payload
    settings = dict(initial)
    previous = [-1] * 16
    flows = (-1,) * 8
    gains = [0] * 128
    answers = []
    for changes, items in frames:
        if changes or not answers:
            settings.update(changes)
            flows = _update(settings, previous, flows, gains)
        answers.append(_select(items, gains))
    return tuple(answers)


def _settings(draw):
    fields = []
    for layer in range(16):
        fields.append((_OPACITY[layer], 96 + draw(160) if draw(12) else 0))
        fields.append((_PARENT[layer], draw(5) - 1))
    fields.extend((key, 128 + draw(128) if draw(10) else 0) for key in _GROUP)
    fields.extend((key, 64 + draw(192)) for key in _FLOW)
    return tuple(fields)


def _job(draw, layer, brush):
    # Fine pens, markers and washes have different coverage distributions.
    if brush < 2:
        pixels = 1 + draw(4096)
    elif brush < 6:
        pixels = 256 + draw(30000)
    else:
        pixels = 12288 + draw(53248) if draw(6) else 65536
    return (layer << 19) | (brush << 16) | (pixels - 1)


def _pan(draw):
    initial = _settings(draw)
    tools = tuple(draw(8) for _ in range(16))
    frames = []
    for gesture in range(8):
        # The visible layers persist while new tile fragments arrive.
        visible = list(range(16))
        for i in range(15, 0, -1):
            j = draw(i + 1)
            visible[i], visible[j] = visible[j], visible[i]
        visible = visible[:6 + draw(4)]
        focus = visible[0]
        if gesture % 3 == 0:
            finish = ((_FLOW[tools[focus]], 64 + draw(192)),)
        elif gesture % 3 == 1:
            finish = ((_GROUP[draw(4)], 64 + draw(192)),)
        else:
            finish = ((_PARENT[focus], draw(5) - 1), (_OPACITY[focus], 255))
        edits = ((), ((_OPACITY[focus], 48 + draw(128)),),
                 ((_OPACITY[focus], draw(256)),), finish)
        for changes in edits:
            items = []
            for layer in visible:
                brush = tools[layer] if draw(5) else draw(8)
                items.extend(_job(draw, layer, brush) for _ in range(12 + draw(19)))
            frames.append((changes, tuple(items)))
    return initial, tuple(frames)


def _variants(draw):
    initial = _settings(draw)
    frames = []
    for page in range(28):
        changes = _settings(draw) if page else ()
        items = tuple(_job(draw, draw(16), draw(8)) for _ in range(140 + draw(101)))
        frames.append((changes, items))
    return initial, tuple(frames)


def cases(seed):
    rand = Random(seed).random

    def draw(n):
        return int(rand() * n)

    return {"ordinary": _pan(draw), "adverse": _variants(draw)}
