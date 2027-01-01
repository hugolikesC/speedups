"""Count beats when a light change coincides with a projection cut.

Two cue tracks count down to the same reveal. Each has up to n cues,
a repeat interval of one to eight beats and a phase within that interval.
Operators can leave up to sixteen beats clear before the reveal. A cue
on the cutoff beat itself is excluded.

The interval shrinks as needed to fit a ten-million-beat cue clock.
For longer test runs both tracks start at n itself and fire every beat
until their respective cutoffs.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    longest = min(8, max(1, 10**7 // max(1, n)))

    def track():
        period = rng.randint(1, longest)
        phase = rng.randrange(period)
        start = max(0, n * period - phase)
        # The phase alone loses no cues. Each quiet beat removes at most one.
        cutoff = rng.randint(0, min(16, n // 4))
        return start, cutoff, -period

    return track() + track()


def total(light_start, light_stop, light_step, cut_start, cut_stop, cut_step):
    lights = range(light_start, light_stop, light_step)
    cuts = range(cut_start, cut_stop, cut_step)
    return sum(1 for beat in lights if beat in cuts)


def check(light_start, light_stop, light_step, cut_start, cut_stop, cut_step):
    """Merge the two cue lists in descending order for a short rehearsal."""
    light, cut = light_start, cut_start
    matches = 0
    while light > light_stop and cut > cut_stop:
        if light == cut:
            matches += 1
            light += light_step
            cut += cut_step
        elif light > cut:
            light += light_step
        else:
            cut += cut_step
    return matches
