"""Five-minute bench reservations for custom cabinet assembly queues."""

from operator import itemgetter
from random import Random

_TICK = 15       # seconds per work unit
_SLOT = 300      # seconds per reserved slot
_SHELF = 5       # work units
_FRONTS = (0, 14, 24, 32)


def label():
    return "Custom cabinet assembly queues"


def _shell_ticks(shell):
    width = 400 + 25 * (shell & 31)
    height = 720 + 360 * (shell >> 5)
    fasteners = (2 * (width + height) + 249) // 250
    return 28 + fasteners + (8 if width >= 900 else 0) + (6 if height >= 1440 else 0)


def _fitting_ticks(fittings):
    shelves = fittings & 7
    drawers = (fittings >> 3) & 3
    fronts = fittings >> 5
    return _SHELF * shelves + 24 * drawers + (4 if drawers else 0) + _FRONTS[fronts]


def score(item):
    """Estimated assembly seconds for a 14-bit cabinet specification."""
    return _TICK * (_shell_ticks(item >> 7) + _fitting_ticks(item & 127))


def post(value):
    return (value + _SLOT - 1) // _SLOT


def _compile():
    """Build a local byte table indexed by the original specification."""
    shells = tuple(map(_shell_ticks, range(128)))

    # The bottom three bits enumerate equally spaced shelf costs.
    bases = map(_fitting_ticks, range(0, 128, 8))
    fittings = b"".join(bytes(range(b, b + 8 * _SHELF, _SHELF)) for b in bases)

    # ladder[t] gives the rounded slots for t units. Allow the whole
    # 256-byte translation window even for unused fitting costs.
    last = post(_TICK * (max(shells) + 255))
    ladder = b"\0" + b"".join(bytes((i,)) * (_SLOT // _TICK)
                              for i in range(1, last + 1))
    rows = {s: fittings.translate(ladder[s:s + 256]) for s in dict.fromkeys(shells)}
    return b"".join(map(rows.__getitem__, shells))


def special(payload):
    """Pay for the complete table once per job and gather each queue in order."""
    _, frames = payload
    slots = _compile()
    # All queues contain at least eight items, so itemgetter returns a tuple.
    return tuple(itemgetter(*items)(slots) for _, items in frames)


def _spec(rng, shell):
    """Pick fittings for this shell, reserving vertical space for drawers."""
    height = 720 + 360 * (shell >> 5)
    drawers = rng.randint(0, min(3, (height - 300) // 180))
    shelves = rng.randint(0, min(7, (height - 180 * drawers) // 225))
    fronts = rng.choice((0, 1) if (shell & 31) < 16 else (0, 2, 3))
    return (shell << 7) | (fronts << 5) | (drawers << 3) | shelves


def _revisions(rng):
    queue = []
    for _ in range(rng.randint(160, 192)):
        if queue and rng.randrange(4) == 0:
            queue.append(queue[-1])  # matching units in one installation
        else:
            queue.append(_spec(rng, rng.randrange(128)))

    frames = [((), tuple(queue))]
    for _ in range(27):
        for i in rng.sample(range(len(queue)), rng.randint(3, 8)):
            shell = queue[i] >> 7 if rng.randrange(4) else rng.randrange(128)
            queue[i] = _spec(rng, shell)
        change = rng.randrange(4)
        if change == 0:
            queue.pop()
        elif change == 1:
            queue.append(_spec(rng, rng.randrange(128)))
        frames.append(((), tuple(queue)))
    return (), tuple(frames)


def _new_batches(rng):
    frames = []
    for _ in range(28):
        items = tuple(_spec(rng, rng.randrange(128)) for _ in range(rng.randint(160, 224)))
        frames.append(((), items))
    return (), tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _revisions(rng), "adverse": _new_batches(rng)}
