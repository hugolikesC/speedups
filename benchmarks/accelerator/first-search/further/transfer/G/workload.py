"""Fixed-size excerpts from synthetic telescope imaging logs.

The search list covers camera names, frame quality and exposure settings.
Two cameras in the instrument catalogue are off duty. Including their names
alongside two active ones guarantees both misses and hits. More specific
phrases come from possible settings, whether or not the survey used them.
"""

from random import Random


_CAMERAS = (
    "Beryl Wide", "WrenCam", "Kite CCD", "Cobalt Mosaic", "Lark Imager",
    "IrisCam", "Ash Wide", "Finch CCD", "QuartzCam", "Opal Mosaic",
)
_FILTERS = ("u", "g", "r", "i", "z", "clear", "H-alpha", "O-III", "S-II")
_SECONDS = (5, 10, 15, 20, 30, 45, 60, 90, 120, 180)
_BINNING = ("1x1 slow", "1x1 fast", "2x2 slow", "2x2 fast")
_NOTES = (
    "guide locked", "tracking steady", "focus stable", "guide reacquired",
    "thin cirrus", "sky gradient", "wind shake", "star trails", "guide drift",
    "saturated core", "high background", "focus drift",
)


def _width(hundredths):
    return f"FWHM {hundredths // 100}.{hundredths % 100:02d} arcsec"


def generate(seed, count, length, terms):
    rng = Random(seed)
    cameras = list(_CAMERAS)
    rng.shuffle(cameras)
    active = cameras[:-2]
    files = []
    for run in range(count):
        camera = active[run % len(active)]
        log = bytearray(f"Run {run + 1:04d} | instrument {camera}\n", "ascii")
        clock = rng.randrange(19 * 3600, 22 * 3600)
        seeing = rng.randrange(75, 211)
        # Each record is longer than 64 bytes. The excerpt may end mid-line.
        for _ in range((length + 63) // 64):
            band = rng.choice(_FILTERS)
            seconds = rng.choice(_SECONDS if "-" not in band else _SECONDS[6:])
            mode = rng.choice(_BINNING)
            width = _width(seeing + rng.randint(-20, 20))
            note = rng.choice(_NOTES if rng.randrange(5) == 0 else _NOTES[:3])
            minutes, second = divmod(clock, 60)
            line = (
                f"{minutes // 60 % 24:02d}:{minutes % 60:02d}:{second:02d} "
                f"field {rng.randrange(10000):04d} | {camera} {band} {seconds}s "
                f"| bin {mode} | {width} | {note}\n"
            )
            log.extend(line.encode("ascii"))
            if len(log) >= length:
                break
            clock += seconds + rng.randint(8, 25)
        files.append(bytes(log[:length]))

    queries = active[:max(2, terms // 8)] + cameras[-2:]
    flags = min(terms // 4, len(_NOTES), terms - len(queries))
    queries.extend(rng.sample(_NOTES, flags))
    settings = [_width(w) for w in range(50, 251)]
    for band in _FILTERS:
        settings.extend(f"{camera} {band}" for camera in cameras)
        for seconds in _SECONDS:
            exposure = f"{band} {seconds}s"
            settings.append(exposure)
            settings.extend(f"{camera} {exposure}" for camera in cameras)
            settings.extend(f"{exposure} | bin {mode}" for mode in _BINNING)
    queries.extend(rng.sample(settings, terms - len(queries)))
    rng.shuffle(queries)
    return tuple(files), tuple(q.encode("ascii") for q in queries)
