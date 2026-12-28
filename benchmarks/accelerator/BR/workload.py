"""Wind history strips for the displays at a garden centre."""

from operator import itemgetter
from random import Random


def label():
    return "Garden centre wind history displays"


def score(item):
    """Convert a one-minute mean in mm/s to tenths of a km/h, half up."""
    return (9 * item + 125) // 250


def post(value):
    """Round the readout to the nearest two km/h and cap the strip at 24 pixels."""
    return min(24, (value + 10) // 20)


def _record(draw, minutes):
    # A changing background wind with short, correlated fluctuations.
    target = speed = 500 + draw(12001)
    readings = []
    for minute in range(minutes):
        if minute and minute % 30 == 0:
            target = max(0, min(15500, target + draw(3001) - 1500))
        speed = max(0, (7 * speed + target) // 8 + draw(1201) - 600)
        readings.append(speed)
    return tuple(readings)


def _requests(tick, history):
    # The most recent three hours, in order from oldest to newest.
    items = history[-90:]                 # Entrance
    if tick % 2 == 0:
        items += history[-30:]            # Patio counter
    if tick % 4 == 0:
        items += history[-120:-60]        # Previous hour for comparison
    if tick % 5 == 0:
        items += history[2::3]            # Cafe overview, every third reading
    return (), items


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    live = _record(draw, 219)
    ordinary = tuple(_requests(t, live[t:t + 180]) for t in range(40))
    adverse = tuple(_requests(t, _record(draw, 180)) for t in range(40))
    return {"ordinary": ((), ordinary), "adverse": ((), adverse)}


def special(payload):
    """Build the composite display scale once, then gather the requested bytes."""
    _, frames = payload
    scale = bytearray((24,)) * 65536
    start = 0
    for height in range(1, 25):
        # First raw reading whose rounded readout reaches 20 * height - 10.
        stop = (250 * (20 * height - 10) - 125 + 8) // 9
        scale[start:stop] = bytes((height - 1,)) * (stop - start)
        start = stop
    # Each frame contains at least eight items, so itemgetter returns a tuple.
    return tuple(itemgetter(*items)(scale) for _, items in frames)
