"""Sort weekly digital sign cues by UTC start, venue, player and layer."""

_DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_OFFSETS = ("-08:00", "-05:00", "-03:30", "+00:00",
            "+01:00", "+05:30", "+05:45", "+09:30")
_WEEK = 10080
_SCALE = 1_000_000


def label():
    return "Weekly digital sign cue ordering"


def _cue(seed, residue):
    number = 104729 * seed + 1009 * residue
    number, venue = divmod(number, 32)
    number, player = divmod(number, 8)
    number, layer = divmod(number, 4)
    day, tick = divmod(number % 672, 96)
    hour, quarter = divmod(tick, 4)
    period = "AM" if hour < 12 else "PM"
    offset = _OFFSETS[venue % len(_OFFSETS)]
    return (f"{_DAYS[day]} {hour % 12 or 12:02d}:{quarter * 15:02d} {period} "
            f"{offset} {venue + 1:03d}.{player + 1:02d}.{layer}").encode("ascii")


def make(seed, n, k):
    if not n:
        return ()
    cues = tuple(_cue(seed, r) for r in range(k))
    batch = b"|B%010d-" % seed
    return tuple(cues[i % k] + batch + b"%04d" % (i + 1) for i in range(n))


def prepare(item):
    """The first 28 bytes form the cue label printed on the run sheet."""
    return item[:28].decode("ascii")


def _local_minute(day, clock, period):
    hour = int(clock[:2]) % 12
    if period == "PM":
        hour += 12
    return (_DAYS.index(day) * 24 + hour) * 60 + int(clock[3:])


def _offset_minutes(zone):
    minutes = int(zone[1:3]) * 60 + int(zone[4:])
    return -minutes if zone[0] == "-" else minutes


def finish(value):
    day, clock, period, zone, destination = value.split()
    local = _local_minute(day, clock, period)
    utc = (local - _offset_minutes(zone)) % _WEEK
    return utc * _SCALE + int(destination.replace(".", ""))


def fast(items):
    """Reuse local times and offset-adjusted destinations independently."""
    if not items:
        return ()
    cues = {}
    starts = {}
    shifts = {}
    targets = {}
    modulus = _WEEK * _SCALE
    output = []
    for item in items:
        cue = item[:28]
        key = cues.get(cue)
        if key is not None:
            output.append(key)
            continue

        stamp = cue[:12]
        start = starts.get(stamp)
        if start is None:
            day, clock, period = stamp.decode("ascii").split()
            start = starts[stamp] = _local_minute(day, clock, period) * _SCALE

        target = cue[13:]
        tail = targets.get(target)
        if tail is None:
            zone = target[:6]
            shift = shifts.get(zone)
            if shift is None:
                shift = shifts[zone] = _offset_minutes(zone.decode("ascii")) * _SCALE
            code = int(target[7:].replace(b".", b""))
            tail = targets[target] = code - shift

        # The destination always fits below one unit of scaled time.
        key = cues[cue] = (start + tail) % modulus
        output.append(key)
    return tuple(output)
