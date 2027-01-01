"""Budget incoming crews' minutes for maintenance jobs spanning a shift change.

Job x starts x intervals after the first job. First and last are the first
job's occupied minute indices, measured from the start of a shift. When
two crews share a job, the next crew finishes the work and records notes.
A job ending exactly at the change needs no handover.
"""

from random import Random


_SOURCE = (
    "sum(notes + gap*x + last + 1 - shift*(1 + ((gap*x + first)//shift)) "
    "for x in range(n) if ((gap*x + first)//shift) < ((gap*x + last)//shift))"
)


def generate(seed, n, h):
    rng = Random(seed)
    shift = rng.choice((360, 480, 600, 720))
    gap = 5 * rng.randint(24, shift // 10)
    duration = 5 * rng.randint(12, gap // 5 - 2)
    # Start the plan one or two jobs before the next shift change.
    remaining = 5 * rng.randint(1, duration // 5 - 1)
    first = shift - remaining - rng.randrange(2) * gap
    return _SOURCE, {
        "n": n,
        "gap": gap,
        "shift": shift,
        "first": first,
        "last": first + duration - 1,
        "notes": rng.randint(3, 10),
    }


def direct(params):
    duration = params["last"] - params["first"] + 1
    remaining = params["shift"] - params["first"]
    total = 0
    for _ in range(params["n"]):
        if duration > remaining:
            total += duration - remaining + params["notes"]
        remaining -= params["gap"]
        if remaining <= 0:
            remaining += params["shift"]
    return total
