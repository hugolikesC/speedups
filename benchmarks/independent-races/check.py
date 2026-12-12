"""Public examples, synthetic reports and exhaustive small charge histories."""
from copy import deepcopy
from itertools import product
from pathlib import Path
from random import Random

if __package__:
    from . import audit
else:
    import audit

HERE = Path(__file__).resolve().parent
NAMES = ["left", "right"]


def accepted(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return False
    return True


def work_check():
    # A fabricated split can have the correct total and a completed winner.
    for policy, weight in (("equal", 1), ("favor_first", 9)):
        for a, b in product(range(1, 24), range(1, 8)):
            limits = dict(zip(NAMES, (a, b)))
            steps = dict.fromkeys(NAMES, 0)
            tick = 0
            while True:
                side = NAMES[int(tick % (weight + 1) == weight)]
                steps[side] += 1
                tick += 1
                if steps[side] == limits[side]:
                    break
            audit.race_record({"winner": side, "steps": steps}, policy, NAMES, limits)
        bad = {"winner": "right", "steps": {"left": weight, "right": 2}}
        limits = {"left": weight + 1, "right": 2}
        assert not accepted(audit.race_record, bad, policy, NAMES, limits)


def summary(tape):
    return len(tape), sum(tape), max(tape, default=0)


def last_side(a, b, weight):
    charged = [0, 0]
    turns = [iter(a), iter(b)]
    side = None
    for _ in range(len(a) + len(b)):
        side = int(charged[0] > weight * charged[1])
        amount = next(turns[side], None)
        if amount is None:
            return None
        charged[side] += amount
    return side


def timed_check():
    # Every feasible order of up to three turns per side, with charges 1..3.
    tapes = [seq for n in range(4) for seq in product(range(1, 4), repeat=n)]
    summaries = set(map(summary, tapes))
    for policy, weight in (("timed", 1), ("timed_first", 9)):
        possible = {(summary(a), summary(b), last_side(a, b, weight))
                    for a, b in product(tapes, repeat=2)}
        for a, b, side in product(summaries, summaries, (0, 1)):
            result = {"winner": NAMES[side]}
            for key, pair in zip(("steps", "charged_ns", "largest_ns"), zip(a, b)):
                result[key] = dict(zip(NAMES, pair))
            limits = {k: max(1, result["steps"][k] + (k != NAMES[side])) for k in NAMES}
            ok = accepted(audit.race_record, result, policy, NAMES, limits)
            assert ok == ((a, b, side) in possible), (policy, a, b, side)


def synthetic(plan, seed):
    """Create independent-format placeholder observations with first-turn exits."""
    cases = []
    rng = Random(seed)
    labels = ["direct", *NAMES, "equal", "favor_first", "timed", "timed_first"]
    isolated = {"left": 1, "right": 3}
    for group in plan["groups"]:
        for i in range(3):
            rounds = []
            for _ in range(2):
                ring, shifts = labels[:], list(range(7))
                rng.shuffle(ring)
                rng.shuffle(shifts)
                for offset in shifts:
                    order = ring[offset:] + ring[:offset]
                    row = {}
                    for name in order:
                        work = isolated.get(name)
                        if name in labels[3:]:
                            work = {"winner": "left", "steps": {"left": 1, "right": 0}}
                            if name.startswith("timed"):
                                work["charged_ns"] = {"left": 42, "right": 0}
                                work["largest_ns"] = {"left": 42, "right": 0}
                        row[name] = [100 + labels.index(name) + len(rounds), work]
                    rounds.append({"order": order, "row": row})
            cases.append({"case": f"{group.lower()}-test-{i}", "methods": NAMES,
                          "isolated": isolated, "rounds": rounds,
                          "median_ns": {k: 106.5 + j for j, k in enumerate(labels)}})
    return {"seed": seed, "cycles": 2, "known": False, "scheduler": plan["scheduler"],
            "runner": plan["runner"], "python": "test", "os": "", "machine": "", "cases": cases}


def main():
    if not __debug__:
        raise RuntimeError("run checks without -O")
    plan = audit.load(HERE / "plan.json")
    known = audit.load(HERE / "known.json")
    out = audit.audit(known, plan)
    assert out["case_count"] == 8 and out["checks"]["medians"] == 56
    assert out["work_totals"]["isolated"]["steps"] == [18942, 40698]
    assert out["policies"]["timed"]["direct"]["wins"] == 2
    for seed in plan["seeds"]:
        data = synthetic(plan, seed)
        out = audit.audit(data, plan)
        assert out["case_count"] == 27 and out["rounds"] == 378
        assert out["policies"]["timed"]["direct"]["sum_ratio"] == 106.5 / 111.5

    for text in ('{"x":1,"x":2}', 'NaN', 'Infinity', '1e1000000000000000000'):
        assert not accepted(audit.decode, text)
    for key, value in (("runner", ""), ("scheduler", ""), ("seed", True), ("cycles", 1)):
        assert not accepted(audit.audit, dict(known, **{key: value}), plan)
    for kind in ("order", "isolated", "median", "winner", "charge", "duplicate", "duration"):
        data = deepcopy(known)
        case = data["cases"][0]
        row = case["rounds"][0]["row"]
        if kind == "order":
            case["rounds"][:2] = reversed(case["rounds"][:2])
        elif kind == "isolated":
            row[case["methods"][0]][1] += 1
        elif kind == "median":
            case["median_ns"]["direct"] += 1
        elif kind == "winner":
            row["equal"][1]["winner"] = "missing"
        elif kind == "charge":
            row["timed"][1]["largest_ns"][case["methods"][0]] = 0
        elif kind == "duplicate":
            data["cases"][1]["case"] = case["case"]
        else:
            row["direct"][0] = True
        assert not accepted(audit.audit, data, plan), kind
    work_check()
    timed_check()
    print("Public record, two synthetic 27-case reports, malformed records and schedules passed")


if __name__ == "__main__":
    main()
