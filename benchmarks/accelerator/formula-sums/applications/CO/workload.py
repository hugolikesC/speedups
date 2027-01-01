"""Size a diagnostic archive for two counters on one periodic pulse feed.

Both counters start at zero. The first pulse arrives after one full period.
The logger reads the counters at different offsets in each polling cycle.
A pulse at the exact read time is included. A pulse between reads therefore
shows up as a one-count difference even when the two clocks agree.

Each poll writes a status header. On a mismatch the logger also saves a
self-contained trace of all polls through this one and one record for
each pulse seen by the later read. All record sizes are in bytes.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    # Times in microseconds. Polls are a little over half a pulse period
    # apart. The two reads span just under half a period within each poll.
    period = rng.randint(16000, 24000)
    step = rng.randint(55*period//100, 63*period//100)
    delay = rng.randrange(46*period//100, period//2)
    early = rng.randrange(step - delay)
    late = early + delay
    params = dict(n=n, step=step, early=early, late=late, period=period,
                  header=rng.randrange(16, 41, 8), sample=rng.randrange(12, 25, 4),
                  pulse=rng.randrange(8, 25, 8))
    source = ("sum(header + sample*(x + 1) + pulse*((step*x + late)//period) "
              "if (step*x + late)//period > (step*x + early)//period "
              "else header for x in range(n))")
    return source, params


def direct(params):
    n, step, period = params["n"], params["step"], params["period"]
    early, late = params["early"], params["late"]
    header, sample, pulse = params["header"], params["sample"], params["pulse"]
    total = 0
    for x in range(n):
        start = step*x
        count = (start + late)//period
        if count > (start + early)//period:
            total += header + sample*(x + 1) + pulse*count
        else:
            total += header
    return total
