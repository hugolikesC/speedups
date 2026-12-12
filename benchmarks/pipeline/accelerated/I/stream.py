"""Full JSON reports from a mixing console and a bank of stage inputs."""

from json.encoder import encode_basestring_ascii
from operator import itemgetter
from random import Random


def _layout(names):
    # Sort raw labels, never their JSON spellings. Percent signs in labels are
    # data, even if they form a valid-looking placeholder.
    ordered = tuple(sorted(names))
    reorder = None
    if ordered != names:
        position = {label: i for i, label in enumerate(names)}
        reorder = itemgetter(*(position[label] for label in ordered))
    labels = [encode_basestring_ascii(label).replace("%", "%%") for label in ordered]
    return labels, reorder


class LevelWriter:
    """A fixed label layout with one decimal conversion per meter."""

    def __init__(self, names):
        labels, self.reorder = _layout(names)
        self.pattern = "[" + ",".join("[" + label + ",%d]" for label in labels) + "]\n"

    def encode(self, values):
        if self.reorder is not None:
            values = self.reorder(values)
        return (self.pattern % values).encode("ascii")


class _Tokens(dict):
    """Keep a small vocabulary without accumulating arbitrary alert messages."""

    def __missing__(self, value):
        token = encode_basestring_ascii(value).encode("ascii")
        if len(self) < 16:
            self[value] = token
        return token


class StatusWriter:
    """Reuse unchanged strips of sixteen adjacent indicators."""

    def __init__(self, names):
        labels, self.reorder = _layout(names)
        rows = [("[" + label + ",%b]").encode("ascii") for label in labels]
        self.patterns = [b",".join(rows[i:i + 16]) for i in range(0, len(rows), 16)]
        self.patterns[0] = b"[" + self.patterns[0]
        self.patterns[-1] += b"]\n"
        self.token = _Tokens({None: b"null"}).__getitem__
        self.blocks = [None] * len(self.patterns)
        self.parts = [b""] * len(self.patterns)
        self.previous = None
        self.reply = None

    def encode(self, values):
        if values == self.previous:
            return self.reply
        ordered = values if self.reorder is None else self.reorder(values)
        for i, pattern in enumerate(self.patterns):
            block = ordered[16 * i:16 * i + 16]
            if block != self.blocks[i]:
                self.parts[i] = pattern % tuple(map(self.token, block))
                self.blocks[i] = block
        self.previous = values
        self.reply = b",".join(self.parts)
        return self.reply


def _draws(seed):
    random = Random(seed).random

    def draw(limit):
        return int(random() * limit)

    return draw


def _levels(seed):
    draw = _draws(seed)
    names = tuple(f"ch.{i:02d}.{kind}" for i in range(1, 65) for kind in ("peak", "rms"))
    nominal = [-155 - draw(400) for _ in range(64)]
    rms = nominal.copy()
    peak = [-960] * 64
    frames = []
    for tick in range(120):
        # Each group of eight channels follows a common half-second envelope.
        if tick % 10 == 0:
            group = [draw(141) - 70 for _ in range(8)]
        frame = []
        for i, base in enumerate(nominal):
            target = base + group[i // 8] + draw(121) - 60
            rms[i] = (3 * rms[i] + target) // 4
            # Peak rises immediately and falls by at most 1 dB per refresh.
            transient = rms[i] + 30 + draw(121)
            peak[i] = min(0, max(peak[i] - 10, transient))
            frame.extend((peak[i], rms[i]))
        frames.append(tuple(frame))
    return names, frames, LevelWriter


def _status(seed):
    draw = _draws(seed)
    names = tuple(f"box.{box:02d}.in.{i:02d}" for box in range(1, 9) for i in range(1, 17))
    initial = ("signal", "signal", "signal", "signal", "quiet", "muted")
    state = [initial[draw(len(initial))] for _ in names]
    hold = [0] * len(names)
    lost = 16 * draw(8)
    frames = []
    for tick in range(144):
        # Clear the clip light after two seconds. Other states persist.
        for i, until in enumerate(hold):
            if until and until == tick:
                state[i] = "signal"
                hold[i] = 0
        if draw(4):
            i = draw(len(names))
            if state[i] == "signal":
                state[i] = ("quiet", "muted", "clip")[draw(3)]
                if state[i] == "clip":
                    hold[i] = tick + 4
            elif state[i] != "clip":
                state[i] = "signal"
        snapshot = state.copy()
        if 60 <= tick < 68:
            snapshot[lost:lost + 16] = [None] * 16
        frames.append(tuple(snapshot))
    return names, frames, StatusWriter


def cases(seed: int) -> dict[str, tuple]:
    return {"meter-levels": _levels(seed), "input-status": _status(seed)}
