"""Synthetic records only. No benchmark runner, cache implementation or clock."""
from collections import Counter
from copy import deepcopy
from itertools import pairwise, permutations
import json

from audit import loads, verify

NAMES = ["direct", "lru", "larger", "unlimited", "chain"]
DESIGN = "01423 12034 23140 34201 40312 32410 43021 04132 10243 21304".split()


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def rounds(pattern):
    return [dict(order=[NAMES[int(j)] for j in row],
                 ns={name: 5*i+j+1 for j, name in enumerate(reversed(NAMES))})
            for i, row in enumerate(pattern)]


def example(name, batches, k):
    # Model the two LRU miss counts by reuse distance in the full history.
    recent, distances = [], []
    peak = chain = 0
    for batch in batches:
        available = set(recent[:k])
        for key in batch:
            if key not in available:
                available.add(key)
                chain += 1
            if key in recent:
                distances.append(recent.index(key))
                recent.remove(key)
            else:
                distances.append(None)
            recent.insert(0, key)
        peak = max(peak, len(available))

    def misses(size):
        return sum(d is None or d >= size for d in distances)

    counts = [len(distances), misses(k), misses(peak), len(recent), chain]
    return dict(name=name, frames=len(batches), outputs=len(distances), peak=peak,
                work={n: [v, len(recent)] for n, v in zip(NAMES, counts)},
                rounds=rounds(DESIGN))


def sample(stage):
    k = int(stage.split("-")[1])
    x = list(map(str, range(k+3)))
    cases = [
        example("strict", [x[:-1]+["0", "0"], ["1"], [x[-1], "2"]], k),
        example("trim", [x[:-2], ["0"], ["1"]], k),
        example("empty-lists", [[], ["0"]*4, []], k),
        example("single-list", [x[:-2]+["0"]], k),
        example("fits", [x[:k], x[:k]], k),
    ]
    expected = [k+7, k+6, k+4, k+3, k+5]
    require([cases[0]["work"][n][0] for n in NAMES] == expected, "strict work example")
    return dict(stage=stage, methods=NAMES.copy(), cases=cases, build_ns={"chain": 1})


def reject(data, reason=""):
    try:
        verify(data)
    except ValueError as exc:
        require(str(exc) and reason in str(exc), ("unexpected rejection", exc))
        return
    raise AssertionError("accepted a corrupted record")


def corruptions():
    base = sample("apps-16")
    c = ("cases", 0)
    w = c + ("work",)
    r = c + ("rounds",)
    row = r + (0,)
    missing = object()
    count = 0
    for path, changes in [
        (("stage",), [missing, [], "apps-016", "apps-32", "familiar-8", "source-16",
                      "familiar-64"]),
        (("methods",), [missing, NAMES[::-1], NAMES[:-1], NAMES + ["other"]]),
        (("methods", 2), ["lru", [], False]),
        (("cases",), [missing, {}, []]),
        (("build_ns",), [[], {}, {"chain": True}, {"chain": 0}]),
        (c, [None, []]),
        (c + ("name",), [missing, "", "trim", 1]),
        (c + ("frames",), [missing, 0, True, 3.0, 2]),
        (c + ("outputs",), [missing, -1, 23.0, 24, True]),
        (c + ("peak",), [missing, True, 0, 18.0, 16, 17, 19, 20]),
        (w, [missing, [], {}]),
        (w + ("unlimited",), [missing, [20, 19], [18, 19], [19, 18]]),
        (w + ("extra",), [[19, 19]]),
        (w + ("chain",), [[23, 19], [19, 19], [21, 20], [21], [21, 19, 0], (21, 19)]),
        (w + ("larger", 0), [18, 22, False]),
        (w + ("lru", 0), [24, 20, 22.0]),
        (w + ("direct", 0), [24, True]),
        (w + ("direct", 1), [0, 19.0]),
        (("cases", 2, "peak"), [True]),
        (("cases", 2, "work", "lru", 0), [True]),
        (("cases", 2, "work", "larger", 1), [True]),
        (("cases", 3, "frames"), [True]),
        (("cases", 4, "work", "lru", 0), [17]),
        (r, [missing, None, rounds(DESIGN[:-1]), rounds(DESIGN + DESIGN[:2])]),
        (row, [None]),
        (row + ("warmup",), [True]),
        (row + ("timed",), [False]),
        (row + ("order",), [missing, {}, NAMES[:-1], NAMES + ["lru"]]),
        (row + ("order", 0), ["lru", "other", None, []]),
        (row + ("ns",), [missing, [], {}]),
        (row + ("ns", "extra"), [1]),
        (row + ("ns", "chain"), [missing, False, True, 0, -1, 1.0, "1"]),
    ]:
        for change in changes:
            data = deepcopy(base)
            obj = data
            for key in path[:-1]:
                obj = obj[key]
            if change is missing:
                del obj[path[-1]]
            else:
                obj[path[-1]] = change
            reject(data)
            count += 1
    return count


def balance_checks():
    data = sample("familiar-64")
    data["cases"] = data["cases"][:2]
    a, b = data["cases"]

    # Every directed neighbor count is right, but the middle positions are wrong.
    pattern = "01234 04132 10243 14203 21304 23140 32410 34201 40312 43021".split()
    expected = Counter(list(permutations("01234", 2))*2)
    require(Counter(e for word in pattern for e in pairwise(word)) == expected, "pair counts")
    a["rounds"] = rounds(pattern)
    reject(data, "positions")

    # All positions balance. Opposite transition errors would cancel if pooled.
    pattern = "01234 12340 23401 34012 40123 02413 13024 24130 30241 41302".split()
    require(all(Counter(col) == Counter("01234"*2) for col in zip(*pattern)), "slot counts")
    a["rounds"] = rounds(pattern)
    b["rounds"] = rounds([word[::-1] for word in pattern])
    reject(data, "neighbors")

    a["rounds"], b["rounds"] = rounds(DESIGN), rounds(DESIGN[::-1])
    for entry in a["rounds"]:
        entry["ns"] = dict.fromkeys(NAMES, 1)
    require(verify(data) is True, "equal durations are allowed")
    count = 0
    for entry in b["rounds"]:
        original = entry["order"]
        for alt in permutations(NAMES):
            if list(alt) != original:
                entry["order"] = list(alt)
                reject(data)
                count += 1
        entry["order"] = original
    require(verify(data) is True, "row order alone must not matter")
    return count


def main():
    for stage in ("apps-16", "apps-64", "familiar-16", "familiar-64"):
        data = sample(stage)
        before = deepcopy(data)
        require(verify(data) is True and data == before, "valid case or mutation")
        require(verify(loads(json.dumps(data, sort_keys=True))) is True, "JSON round trip")
    for raw in ('{"a":0,"a":0}', '{"ns":{"lru":0,"lru":1}}', '{"time":NaN}'):
        try:
            loads(raw)
        except ValueError:
            continue
        raise AssertionError("accepted invalid JSON record")
    print("Verified all four stages with five synthetic cases per stage.")
    print(f"Rejected {corruptions()} field errors, {balance_checks()} order substitutions, "
          "two isolated balance errors and three malformed JSON examples.")


if __name__ == "__main__":
    main()
