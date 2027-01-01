"""Score start offsets for two tracks in a stage rehearsal.

The lighting track runs at 25 frames per second and the projected
captions at 30. In ticks of 1/150 second their frames last 6 and 5
ticks respectively. Adding x and y leader frames delays the lighting
cue relative to the caption cue by 6*x - 5*y ticks.

Each trial has separate limits on how early or late lighting may start.
The shared leader buffer must also have one slot left for the cue mark.
The director specifies a desired signed delay in ticks. Weight its
squared error by the number of frames stored across both tracks,
including both leaders. Sum these scores across all admissible trials.
"""

from random import Random


_SOURCE = (
    "sum((frames + x + y) * (6 * x - 5 * y - phase)**2 "
    "for x in range(n) for y in range(h) "
    "if 6 * x - 5 * y <= late and 5 * y - 6 * x <= early and x + y < slots)"
)


def generate(seed, n, h):
    rng = Random(seed)
    seconds = rng.randint(3, 45)
    # Each start tolerance allows roughly one eighth of that track's
    # full delay span. Each track contributes part of its search range
    # to the shared buffer, in addition to the reserved marker slot.
    params = {
        "n": n,
        "h": h,
        "frames": (25 + 30) * seconds,
        "phase": rng.randint(-12, 12),
        "late": n * rng.randint(63, 96) // 100,
        "early": h * rng.randint(55, 82) // 100,
        "slots": 1 + (n * rng.randint(36, 48) + h * rng.randint(36, 48)) // 100,
    }
    return _SOURCE, params


def direct(params):
    n, h = params["n"], params["h"]
    if not n or not h:
        return 0
    frames, phase = params["frames"], params["phase"]
    lower, upper = -params["early"], params["late"]
    slots = params["slots"]
    captions = range(h)
    total = 0
    for x in range(n):
        lighting = 6 * x
        for y in captions:
            gap = lighting - 5 * y
            if lower <= gap <= upper:
                leaders = x + y
                if leaders < slots:
                    error = gap - phase
                    total += (frames + leaders) * error * error
    return total
