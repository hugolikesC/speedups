"""Deterministic checks for boundary searches, using plain joined rows as oracle."""

from itertools import product
import json
from random import Random

if __package__:
    from .crossings import _groups, _occurrences, search
else:
    from crossings import _groups, _occurrences, search


SEED = 0x41424344


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def compare(head, tails, needle, tag):
    require(head and needle and needle not in head, (tag, "bad fixture"))
    before = tuple(tails)
    expected = [(head + tail).find(needle) for tail in before]
    got = search(head, tails, needle)
    if expected != got:
        for i, (a, b) in enumerate(zip(expected, got)):
            if a != b:
                raise AssertionError((tag, i, a, b, len(head), len(needle)))
        raise AssertionError((tag, "wrong output length or type"))
    require(before == tuple(tails), (tag, "mutated tails"))
    return len(expected)


def both(head, tails, needle, tag):
    count = compare(head, tails, needle, (tag, "str"))
    return count + compare(head.encode(), [t.encode() for t in tails], needle.encode(),
                           (tag, "bytes"))


def exact_groups(head, needle, cap):
    expected = [q for q in range(min(len(head), len(needle)-1),
                                 max(0, len(needle)-cap-1), -1)
                if head.endswith(needle[:q])]
    actual = []
    for low, high, step in _groups(head, needle, cap):
        require(step > 0 and 0 < low <= high < len(needle), (low, high, step))
        actual.extend(range(high, low-1, -step))
        if high != low:
            block = needle[high-step:high]
            # Directly test the nontrivial-rotation condition behind the
            # first-occurrence shortcut. All long stress fixtures use small d
            # or a single large block that fits comfortably in this check.
            require(block not in (block + block)[1:-1], ("proper power", low, high, step))
    require(actual == expected, ("overlaps", len(head), len(needle), cap, actual, expected))


def exhaustive():
    words = ["".join(w) for width in range(1, 6) for w in product("ab", repeat=width)]
    tails = ["", *words[:30]]
    rows = groups = 0
    for head in words[:30]:
        for needle in words:
            if needle in head:
                continue
            rows += both(head, tails, needle, (head, needle))
            for cap in range(len(needle)+1):
                exact_groups(head, needle, cap)
                groups += 1
    return rows, groups


def occurrence_controls():
    # The optimistic last occurrence can fail after arbitrarily many hits.
    checks = 0
    for unit in ("a", "ab", "aba", "xyxxyz", "\0é", "🌌Ω🌌"):
        pattern = unit*31
        width = len(pattern)
        for extra in (0, 1, 2, 7, 18, 30, 31):
            text = unit*(31+extra)+"#"+pattern
            for offset in (0, 1, 3):
                hits = [i for i in range(offset, offset+width+1)
                        if text.startswith(pattern, i)]
                result = _occurrences(text, pattern, offset, offset+width)
                actual = [] if result is None else list(range(result[0], result[1]+1, result[2]))
                require(actual == hits, ("occurrences", unit, extra, offset, result, hits))
                checks += 1
    return checks


def periodic_controls():
    rows = 0
    for unit in ("a", "ab", "aba", "abcdabc", "🙂β", "\0☀\0", "\U0010ffff"):
        head, needle = unit*130, unit*110+"!"
        tails = ["", "!", "?" + unit+"!", "??"+unit+"!", unit+"?",
                 unit*2+"!"+needle, "X"*len(unit)+unit+"!", "!!"+needle]
        tails.extend(unit*i+"!" for i in (1, 2, 8, 31, 63, 109, 110, 111))
        rows += both(head, tails, needle, ("period", unit))
        exact_groups(head, needle, len(needle))
        # A fully periodic suffix may be part of a crossing at every phase.
        rows += both(unit*64, [unit*i for i in (0, 1, 2, 5, 6, 7, 70, 90)],
                     unit*70, ("periodic suffix", unit))
    # These nested borders have widely separated, changing gaps.
    chain = ["xy"]
    for i in range(9):
        chain.append(chain[-1]+chr(65+i)+chain[-1])
    head = chain[-1]
    needle = head+"!"
    exact_groups(head, needle, len(needle))
    rows += both(head, [needle[len(w):] for w in chain] + ["", "?"+needle],
                 needle, "nested borders")
    rows += compare(b"\xff\0"*250, [b"\x80", b"\xff\0\x80", b"\xff\x80", b""],
                    b"\xff\0"*200+b"\x80", "raw bytes")
    return rows


def randomized():
    rng = Random(SEED)
    rows = 0
    alphabet = "ab\0é水🟢"

    def word(size):
        return "".join(rng.choices(alphabet, k=size))

    for case in range(192):
        unit = word(rng.randrange(1, 18))
        head = word(rng.randrange(16)) + unit*rng.randrange(1, 48)
        q = rng.randrange(1, len(head)+1)
        suffix = word(rng.randrange(20))+"!"
        needle = head[-q:]+suffix
        tails = ["", suffix, suffix+word(7), word(13), needle, "?" + needle,
                 unit*rng.randrange(20)+suffix, word(17)+needle+suffix]
        rows += both(head, tails, needle, case)
        exact_groups(head, needle, rng.randrange(len(needle)+1))
    return rows


def stress():
    rows = 0
    for unit in ("a", "ab", "🌿λ"):
        copies = 65536//len(unit)
        head = unit*(copies+5)
        needle = unit*copies+"!"
        tails = [unit*n+"!" for n in (0, 1, 2, 8, 64, 255, 1024)]
        tails.extend(["", "?", "?" + unit + "!", unit*1000+"?"])
        rows += both(head, tails, needle, ("long", unit))
    # A possible match can begin in the tail after all crossings fail.
    head = "ab"*16000
    needle = "ab"*15999+"xy"
    tails = ["ab"*64+"x", "", "!"+needle, "xy"+needle, "a"*200+needle]
    rows += both(head, tails, needle, "late tail match")
    require(search(head, iter(tails), needle) == [(head+t).find(needle) for t in tails],
            "one-shot tails")
    require(search(head, [], needle) == [], "empty batch")
    return rows


def run():
    rows, groups = exhaustive()
    return {
        "exhaustive_rows": rows,
        "exhaustive_overlap_sets": groups,
        "occurrence_ranges": occurrence_controls(),
        "periodic_rows": periodic_controls(),
        "random_rows": randomized(),
        "stress_rows": stress(),
        "seed": SEED,
    }


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True))
