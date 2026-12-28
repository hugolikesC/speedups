"""Count source sample frames touched by each sound edit."""


def label():
    return "Sound edit ranges to source sample frame counts"


def unique(seed, n):
    def stamp(ms):
        minutes, within = divmod(ms, 60_000)
        hours, minutes = divmod(minutes, 60)
        return b"%02d%02d%05d" % (hours, minutes, within)

    rates = (44_100, 48_000, 88_200, 96_000, 192_000)
    microphones = (b"BOOM", b"ROOM", b"SPOT", b"PLANT")
    rows = []
    for cut in range(n):
        start = (seed * 61_837 + cut * 37_031) % 86_400_000
        end = start + 1 + (seed * 6_959 + cut * 12_007) % 29_000
        rate = rates[(seed + cut) % len(rates)]
        # Linked microphone lanes share the same source interval.
        lanes = 1 + (seed + 3 * cut + cut // 7) % len(microphones)
        head = b"%s,%s,%06d,R%d-C%04d-" % (stamp(start), stamp(end), rate, seed, cut)
        for lane in microphones[:lanes]:
            rows.append(head + lane)
            if len(rows) == n:
                return tuple(rows)
    return ()


def convert(item):
    left, right, rate, _ = item.split(b",", 3)
    hz = int(rate)
    # The final five digits SSmmm are milliseconds within a minute.
    start = (60 * int(left[:2]) + int(left[2:4])) * 60_000 + int(left[4:])
    end = (60 * int(right[:2]) + int(right[2:4])) * 60_000 + int(right[4:])
    return (end * hz + 999) // 1000 - (start * hz) // 1000


def fast(items):
    if not items:
        return ()
    if len(items) == 1:
        return (convert(items[0]),)

    rows = dict.fromkeys(items)
    if len(rows) == 1:
        return (convert(items[0]),) * len(items)
    intervals = {}
    for row in rows:
        key = row[:26]  # Both timestamps and the rate, excluding the lane label.
        count = intervals.get(key)
        if count is None:
            start = int(key[:9])
            end = int(key[10:19])
            hz = int(key[20:])
            # Packed time treats a minute as 100 seconds. Correct the
            # difference, leaving both endpoints shifted by whole seconds.
            minute_codes = end // 100_000 - start // 100_000
            if minute_codes:
                hours = end // 10_000_000 - start // 10_000_000
                end -= 40_000 * minute_codes + 2_400_000 * hours
            count = (end * hz + 999) // 1000 - (start * hz) // 1000
            intervals[key] = count
        rows[row] = count

    if len(rows) == len(items):
        return tuple(rows.values())
    return tuple(map(rows.__getitem__, items))
