"""Exact short-circuit decisions on interleaved event streams."""

from random import Random


def label():
    return (
        "Flag parcel manifests containing a watched handling code",
        "Check production orders against available machine capabilities",
        "Recognize noisy 8 by 8 print marks from several scanners",
        "Inspect changing print marks with little scanner affinity",
    )


def _code(frame, watched):
    for field in frame.split(b'|'):
        if field in watched:
            return field
    return None


def _station(need, capacities):
    for cap in capacities:
        if cap & need == need:
            return cap
    return None


def _mark(image, references):
    for pattern in references:
        if (image ^ pattern).bit_count() <= 4:
            return pattern
    return None


def _has_code(frame, code):
    return b'|' + code + b'|' in frame


def _can_make(need, cap):
    return cap & need == need


def _close(image, pattern):
    return (image ^ pattern).bit_count() <= 4


def _prepare(kind, rules):
    if kind == 'codes':
        return _code, _has_code, frozenset(rules)
    if kind == 'stations':
        return _station, _can_make, rules
    return _mark, _close, rules


def direct(payload):
    kind, rules, events = payload
    find, _, index = _prepare(kind, rules)
    return tuple(find(value, index) is not None for _, value in events)


def _capability_index(capacities, events):
    # Posting lists packed into integer bitsets, one bit per machine.
    postings = [0] * 256
    for i, mask in enumerate(capacities):
        bit = 1 << i
        while mask:
            low = mask & -mask
            postings[low.bit_length() - 1] |= bit
            mask -= low
    all_machines = (1 << len(capacities)) - 1
    out = []
    for _, need in events:
        possible = all_machines
        while need and possible:
            low = need & -need
            possible &= postings[low.bit_length() - 1]
            need -= low
        out.append(bool(possible))
    return tuple(out)


def _band_index(patterns, events):
    # At most four changed pixels leave at least one of five bands intact.
    bands = []
    for shift in (0, 13, 26, 39, 52):
        buckets = {}
        for pat in patterns:
            buckets.setdefault((pat >> shift) & 8191, []).append(pat)
        bands.append((shift, buckets))
    out = []
    for _, image in events:
        for shift, buckets in bands:
            candidates = buckets.get((image >> shift) & 8191)
            if candidates and _mark(image, candidates) is not None:
                out.append(True)
                break
        else:
            out.append(False)
    return tuple(out)


def strong(payload):
    kind, rules, events = payload
    if kind == 'codes':
        disjoint = frozenset(rules).isdisjoint
        return tuple(not disjoint(frame.split(b'|')) for _, frame in events)
    if kind == 'stations':
        return _capability_index(rules, events)
    return _band_index(rules, events)


def optimized(payload):
    """Try the last successful rule for this source, always checking it anew."""
    kind, rules, events = payload
    find, verify, index = _prepare(kind, rules)
    previous = {}
    lookup = previous.get
    out = []
    cold = 0
    for source, value in events:
        rule = lookup(source)
        if rule is not None and verify(value, rule):
            out.append(True)
            continue
        cold += 1
        if cold == 48 and len(out) < 64:
            # Include the current, still unanswered event in the fallback.
            return tuple(out) + strong((kind, rules, events[len(out):]))
        rule = find(value, index)
        if rule is not None:
            previous[source] = rule
        out.append(rule is not None)
    return tuple(out)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def bits():
        return (pick(1 << 32) << 32) | pick(1 << 32)

    def stream(kind, rules, changing=False):
        # Producers keep their current job for a while, then independently switch.
        origins = 16 + pick(9)
        active = [pick(len(rules)) for _ in range(origins)]
        events = []
        for _ in range(512 + pick(97)):
            source = pick(origins)
            if changing or pick(48) == 0:
                active[source] = pick(len(rules))
            anchor = rules[active[source]]
            unusual = pick(32) == 0
            if kind == 'codes':
                fields = [f'R{pick(100000):05}'.encode('ascii')
                          for _ in range(36 + pick(24))]
                if not unusual:
                    fields[pick(len(fields))] = anchor
                value = b'|' + b'|'.join(fields) + b'|'
            elif kind == 'stations':
                value = bits() if unusual else anchor & bits()
            elif unusual:
                value = bits()
            else:
                value = anchor
                for _ in range(1 + pick(4)):
                    value ^= 1 << pick(64)
            events.append((source, value))
        return kind, rules, tuple(events)

    codes = tuple(f'R{i * 1500 + pick(1500):05}'.encode('ascii') for i in range(64))
    stations = tuple(bits() & bits() for _ in range(72))
    marks = tuple(bits() for _ in range(80))
    return {
        'first': stream('codes', codes),
        'second': stream('stations', stations),
        'third': stream('marks', marks),
        'adverse': stream('marks', tuple(bits() for _ in range(80)), changing=True),
    }
