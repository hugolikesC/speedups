"""Score clock alignment across recent and archived timing samples.

A playback log has one sample per second, newest first. The modeled clock
offset x seconds ago is today's offset in nanoseconds plus x times the
drift in nanoseconds per second. A review gives recent samples more weight
because their timestamps still have full precision.

In this synthetic archive an older timestamp has an extra error of plus
or minus spread nanoseconds, equally likely. For an offset d, averaging
the two squared errors gives d squared plus spread squared. The score is
the sum of expected squared errors in nanoseconds squared, weighted by
integer confidence points.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    # The oldest third or quarter of the log has moved to the archive.
    # Round its length to the nearest sample, rounding ties up.
    divisor = rng.randint(3, 4)
    cutoff = n - (n + divisor // 2) // divisor
    archive = rng.randint(1, 4)
    recent = rng.randint(2 * archive, 3 * archive)
    params = dict(n=n, cutoff=cutoff, recent=recent, archive=archive,
                  offset=rng.randint(40, 200), drift=rng.randint(1, 16),
                  spread=rng.randint(5, 20))
    source = ("sum(recent * (offset + drift * x)**2 if x < cutoff "
              "else archive * ((offset + drift * x)**2 + spread**2) "
              "for x in range(n))")
    return source, params


def direct(params):
    n = params["n"]
    cutoff = params["cutoff"]
    recent = params["recent"]
    archive = params["archive"]
    offset = params["offset"]
    drift = params["drift"]
    variance = params["spread"] ** 2
    total = 0
    for x in range(n):
        delta = offset + drift * x
        squared = delta * delta
        if x < cutoff:
            total += recent * squared
        else:
            total += archive * (squared + variance)
    return total
