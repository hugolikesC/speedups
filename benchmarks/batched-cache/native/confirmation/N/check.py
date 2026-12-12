"""Verify generated requests, rounding and segment clipping without a cache."""

from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json

import cases


# Digests of the ordered request lists, using compact ASCII JSON.
INPUTS = {
    325741: ("6c7342d7ad61eaf60d50690251c6e5fa1b5eee95e9e4d546f2dae6fa562ac49c",
             "5c9a7447a97ac03110e36a08a003c85d65c7a6fc1ed7e3b2088ac13bfab4f3b8"),
    918353: ("9feb9a1d3d12de6951e48ac057a05db9a1faae25bdc706706c9676f046606aad",
             "d55c27f410bc6277588a76f83039db35f65e5b7905abf16c3744fb5cde1d4aa5"),
}


def require(ok, where):
    if not ok:
        raise AssertionError(where)


def reference(segment):
    # Enumerate the endpoints and all intersections with the four edge lines.
    x, y, u, v = segment
    times = [Fraction(0), Fraction(1)]
    if x != u:
        times += [Fraction(edge - x, u - x) for edge in (0, 29700)]
    if y != v:
        times += [Fraction(edge - y, v - y) for edge in (0, 21000)]
    points = []
    for t in sorted(times):
        if 0 <= t <= 1:
            a, b = (1 - t) * x + t * u, (1 - t) * y + t * v
            if 0 <= a <= 29700 and 0 <= b <= 21000:
                points.append((int(a + Fraction(1, 2)), int(b + Fraction(1, 2))))
    if not points or points[0] == points[-1]:
        return None
    return b"".join(z.to_bytes(2, "big") for z in points[0] + points[-1])


def verify_stroke(evaluate, key):
    segment = tuple(map(int, key.split(",")))
    want = reference(segment)
    got = evaluate(key)
    require(type(got) is type(want) and got == want, key)
    reverse = ",".join(map(str, segment[2:] + segment[:2]))
    require(evaluate(reverse) == (None if want is None else want[4:] + want[:4]), reverse)
    return segment, got


def verify_rulers(evaluate, batches):
    require(len(batches) == 30, "redraw count")
    previous = None
    for i, batch in enumerate(batches):
        step = (4, 2, 1)[i // 10]
        require(len(batch) == 34, "ruler length")
        labels = list(map(int, batch))
        for axis in (labels[:21], labels[21:]):
            require(all(b - a == step for a, b in zip(axis, axis[1:])), "tick order")
        centre = labels[10], labels[27]
        if i and i % 10 == 0:
            require(centre == previous, "zoom centre")
        elif i:
            pan = (centre[0] - previous[0]) * (-1 if step == 2 else 1)
            require(pan in (step, 2 * step) and abs(centre[1] - previous[1]) <= step, "pan")
        previous = centre
        for tick in batch:
            mm = Decimal(tick) * Decimal("25.4") / 16
            want = int(mm.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) * 100)
            got = evaluate(tick)
            require(type(got) is int and got == want, tick)
    require(evaluate("-2") == -318 and evaluate("+2") == 318, "signed ties")


def verify_hatches(evaluate, batches):
    require(len(batches) == 24, "patch count")
    paths = set()
    for batch in batches:
        require(25 <= len(batch) <= 49 and len(batch) % 2, "stroke count")
        centre_steps = []
        for i, key in enumerate(batch):
            (x, y, u, v), answer = verify_stroke(evaluate, key)
            inside = 0 <= x <= 29700 and 0 <= u <= 29700 and 0 <= y <= 21000 and 0 <= v <= 21000
            paths.add("absent" if answer is None else "inside" if inside else "clipped")
            direction, centre = (u - x, v - y), (x + u, y + v)
            if i:
                require(direction == (-prior[0], -prior[1]), "pen direction")
                dx, dy = centre[0] - last[0], centre[1] - last[1]
                require(dx * direction[0] + dy * direction[1] == 0, "normal offset")
                centre_steps.append((dx, dy))
            prior, last = direction, centre
        require(len(set(centre_steps)) == 1 and centre_steps[0] != (0, 0), "pitch")
    require(paths == {"absent", "clipped", "inside"}, "stroke coverage")


def check():
    for seed, expected in INPUTS.items():
        streams = list(cases.cases(seed))
        require([s[0] for s in streams] == ["n-ruler-redraw", "n-hatch-export"], "names")
        for stream, digest, verify in zip(streams, expected, (verify_rulers, verify_hatches),
                                          strict=True):
            name, evaluate, batches = stream
            require(type(stream) is tuple and type(batches) is list, name)
            require(all(type(b) is list and b for b in batches), name)
            keys = [k for b in batches for k in b]
            require(all(type(k) is str for k in keys) and 450 <= len(keys) <= 1800, name)
            require((len(set(keys)) == len(keys)) == (name == "n-hatch-export"), "reuse")
            verify(evaluate, batches)
            payload = json.dumps(batches, separators=(",", ":")).encode("ascii")
            require(sha256(payload).hexdigest() == digest, (seed, name, "request order"))
    points = list(product((-1, 0, 1, 29699, 29700, 29701), (-1, 0, 1, 20999, 21000, 21001)))
    for a, b in product(points, repeat=2):
        verify_stroke(cases.clip, ",".join(map(str, a + b)))
    verify_stroke(cases.clip, "-1,1,3,-2")  # Both intersections round to the origin.
    print("PASS both seeds, every request and 1,297 boundary segments")


if __name__ == "__main__":
    check()
