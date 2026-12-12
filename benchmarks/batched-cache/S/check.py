"""Synthetic audit tests, including all two- and three-method order multisets."""
from collections import Counter
from copy import deepcopy
from itertools import combinations_with_replacement, pairwise, permutations
import json

from audit import _object, verify


def require(ok, message):
    if not ok:
        raise AssertionError(message)


# Handwritten balanced designs. Repeated complete orders are legal.
DESIGNS = {
    2: "01 10 10 01",
    3: "012 021 102 120 201 210",
    4: "0132 1203 2310 3021 3021 0132 2310 1203",
    5: "01423 12034 23140 34201 40312 32410 43021 04132 10243 21304",
}


def rows(names, design):
    return [{"order": [names[int(i)] for i in row],
             "ns": {name: 1 + 7*r + j for j, name in enumerate(reversed(names))}}
            for r, row in enumerate(design)]


def sample(m):
    names = ["lru", "direct", "first", "second", "third"][:m]
    work = dict(zip(names, (122, 160, 70, 122, 96)))
    return {
        "methods": names,
        "cases": [
            {"name": name, "frames": frames, "outputs": count,
             "work": {k: ([v, 70] if count else [0, 0]) for k, v in work.items()},
             "rounds": rows(names, DESIGNS[m].split())}
            for name, frames, count in [("full", 3, 160), ("empty", 5, 0)]
        ],
    }


def verdict(data):
    try:
        result = verify(data)
    except ValueError as exc:
        require(str(exc), "empty diagnostic")
        return str(exc)
    require(result is True, "success must return True")
    return ""


def valid_cases():
    records = [sample(i) for i in DESIGNS]
    equal = sample(3)
    equal["cases"][0]["work"] = {k: [160, 160] for k in equal["methods"]}
    equal["cases"][0]["rounds"][1]["ns"]["lru"] = 2**80
    equal["cases"][0]["rounds"][0].update(timed=True, warmup=False)
    equal["methods"].reverse()
    equal["cases"][0]["rounds"].reverse()
    equal["stage"] = "example"
    records.append(json.loads(json.dumps(equal, sort_keys=True)))
    single = sample(3)
    single["cases"][0]["work"] = {k: [160 if k == "direct" else 1, 1]
                                    for k in single["methods"]}
    records.append(single)
    records.append({"methods": single["methods"], "cases": single["cases"][1:]})
    for data in records:
        before = deepcopy(data)
        error = verdict(data)
        require(not error, "valid record rejected " + error)
        require(data == before, "record modified")
    return len(records)


def corruptions():
    missing = object()
    base = sample(4)
    case = ("cases", 0)
    work = case + ("work",)
    rs = case + ("rounds",)
    row = rs + (0,)
    timing = row + ("ns",)
    total = 0
    for path, changes in [
        (("methods",), [missing, None, (), [], ["direct"], ["lru"],
                        ["direct", "lru", "direct"], ["direct", "lru", " "]]),
        (("methods", 2), [True, [], "lru", 1]),
        (("cases",), [missing, {}, [], None]),
        (case, [[], None]),
        (case + ("name",), [missing, "", "empty", 4]),
        (case + ("frames",), [missing, 0, -1, True, 3.0]),
        (case + ("outputs",), [missing, -1, False, 160.0, 159]),
        (("cases", 1, "outputs"), [False, 1]),
        (work, [missing, [], {}]),
        (work + ("extra",), [[1, 1]]),
        (work + ("first",), [missing, None, (70, 70), [70], [70, 70, 70],
                              [69, 70], [122, 69], [123, 70], [True, 1],
                              [70.0, 70], [70, 70.0], [70, True], [70, -1], [70, 0]]),
        (work + ("second", 0), [123, -1]),
        (work + ("lru", 0), [161, 121, 122.0]),
        (work + ("direct", 0), [159, 161, 160.0]),
        (work + ("direct", 1), [69, 0]),
        (("cases", 1, "work", "direct", 0), [False, 1]),
        (rs, [missing, None, [], base["cases"][0]["rounds"][:-2],
              base["cases"][0]["rounds"] + base["cases"][0]["rounds"][:2]]),
        (row, [False, []]),
        (row + ("timed",), [False]),
        (row + ("warmup",), [True]),
        (row + ("order",), [missing, None, [], base["methods"][:-1], base["methods"]*2]),
        (row + ("order", 0), ["direct", "other", [], False]),
        (timing, [missing, [], {}]),
        (timing + ("third",), [1]),
        (timing + ("lru",), [missing, 0, -1, True, 1.0, "1", None]),
    ]:
        for replacement in changes:
            data = deepcopy(base)
            obj = data
            for part in path[:-1]:
                obj = obj[part]
            if replacement is missing:
                del obj[path[-1]]
            else:
                obj[path[-1]] = replacement
            require(verdict(data), (path, replacement))
            total += 1
    one = sample(3)
    one["cases"][0]["work"] = {"direct": [160, 1], "lru": [2, 1], "first": [1, 1]}
    require("only distinct ID" in verdict(one), "one-key cold cache")
    for pair in one["cases"][0]["work"].values():
        pair[1] = 0
    require(verdict(one), "positive outputs without any called IDs")

    for source in ("ns", "work"):
        data = deepcopy(base)
        first = data["cases"][0]
        mapping = first["rounds"][0]["ns"] if source == "ns" else first["work"]
        mapping["extra"] = mapping.pop("second")
        require(verdict(data), "unknown key replacing a method in " + source)

    # A matching grand total must not conceal two wrong direct call counts.
    pooled = sample(4)
    pooled["cases"][1] = deepcopy(pooled["cases"][0])
    pooled["cases"][1]["name"] = "another"
    pooled["cases"][0]["work"]["direct"][0] += 1
    pooled["cases"][1]["work"]["direct"][0] -= 1
    require("direct calls" in verdict(pooled), "pooled outputs")
    return total + 5


def reference(design):
    n = len(design[0])
    slots = all(Counter(col) == Counter(list(range(n))*2) for col in zip(*design))
    edges = Counter(edge for row in design for edge in pairwise(row))
    return slots, edges == Counter(list(permutations(range(n), 2))*2)


def designs():
    tested = accepted = 0
    for m in (2, 3):
        data = sample(m)
        for pattern in combinations_with_replacement(permutations(range(m)), 2*m):
            data["cases"][0]["rounds"] = rows(data["methods"], pattern)
            good = not verdict(data)
            require(good == all(reference(pattern)), ("balance", pattern))
            tested += 1
            accepted += good

    # Balanced transitions, wrong middle positions.
    data = sample(4)
    wrong = [tuple(map(int, s)) for s in "0123 0123 1032 1320 2031 2130 3021 3102".split()]
    require(reference(wrong) == (False, True), "position control")
    data["cases"][0]["rounds"] = rows(data["methods"], wrong)
    require("position" in verdict(data), "position imbalance missed")

    # Positions balance in each case. Ordered transitions only balance if pooled.
    data = sample(3)
    cyclic = [(0, 1, 2), (1, 2, 0), (2, 0, 1)]*2
    require(reference(cyclic) == (True, False), "transition control")
    data["cases"][0]["rounds"] = rows(data["methods"], cyclic)
    data["cases"][1]["rounds"] = rows(data["methods"], [r[::-1] for r in cyclic])
    require("before" in verdict(data), "transition imbalance missed")
    return tested, accepted


def main():
    valid = valid_cases()
    bad = corruptions()
    tested, accepted = designs()
    try:
        json.loads('{"ns":{"lru":12,"lru":34}}', object_pairs_hook=_object)
    except ValueError as exc:
        require("repeated" in str(exc), "duplicate key diagnostic")
    else:
        raise AssertionError("duplicate JSON key accepted")
    print(f"Passed {valid} valid records, {bad} field corruptions and a repeated JSON key.")
    print(f"Checked {tested} order multisets ({accepted} balanced) and two isolated balance errors.")


if __name__ == "__main__":
    main()
