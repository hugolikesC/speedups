"""Carton assignments. Optionally pass the directory containing experiment.py."""

from collections import Counter, OrderedDict, namedtuple
from itertools import accumulate, chain, product
from random import Random
import sys


Plan = namedtuple("Plan", "select prepare stages")


def key(quantity, capacity):
    return (min(255, max(0, quantity)) << 8) + min(255, max(8, capacity))


def fill(code):
    n, size = divmod(code, 256)
    return bytes(min(size, max(0, n - j * size)) for j in range(32))


def intervals(ends):
    return b"".join(bytes((a + 1, b)) if a < b else b"\0\0"
                    for a, b in zip(b"\0" + ends, ends))


def rack(data):
    # Four shelves of eight cartons, traversed in alternating directions.
    return b"".join(data[i:i + 2] for s in range(0, 64, 16)
                    for i in (range(s + 14, s - 1, -2) if s % 32 else range(s, s + 16, 2)))


CARTONS = Plan(key, fill, (lambda counts: bytes(accumulate(counts)), intervals, rack))


def reference(initial, jobs, frames):
    """Compute each label's unit range directly, without the pipeline."""
    src = list(initial)
    for frame in chain([()], frames):
        for i, value in frame:
            src[i] = value
        answer = []
        for a, b in jobs:
            n, size = max(0, min(src[a], 255)), max(8, min(src[b], 255))
            labels = bytearray(64)
            for box in range((n + size - 1) // size):
                slot = box ^ 7 if box & 8 else box
                labels[slot * 2] = box * size + 1
                labels[slot * 2 + 1] = min(n, (box + 1) * size)
            answer.append(bytes(labels))
        yield answer


def independent(plan, initial, jobs, frames, policy, k, limit, w):
    """Sparse direct, LRU, or a recency list of live indices and parked bytes."""
    if k < 1 or limit < 0 or policy not in ("direct", "lru", "split", "flex"):
        raise ValueError("invalid capacity, limit or policy")
    src = list(initial)
    users = [[] for _ in src]
    for row, pair in enumerate(jobs):
        for i in pair:
            users[i].append(row)
            w["index_edges"] += 1
    codes = [None] * len(jobs)
    values = [None] * len(jobs)
    directory = OrderedDict()
    parked = 0

    def compute(code):
        data = plan.prepare(code)
        w["prepares"] += 1
        w["prepared_bytes"] += len(data)
        for stage in plan.stages:
            data = stage(data)
            w["stages"] += 1
            w["stage_bytes"] += len(data)
        return data

    def charge(data):
        nonlocal parked
        parked += 1
        w["retained_bytes"] += len(data)
        w["peak_bytes"] = max(w["peak_bytes"], w["retained_bytes"])

    def uncharge(data):
        nonlocal parked
        parked -= 1
        w["retained_bytes"] -= len(data)

    def discard():
        tag, entry = directory.popitem(last=False)
        w["evictions"] += 1
        if type(entry) is bytes:
            uncharge(entry)
        return tag

    def fetch(code, row):
        if policy == "direct":
            return compute(code)
        w["probes"] += 1
        if policy == "lru":
            data = directory.get(code)
            if data is not None:
                w["hits"] += 1
                directory.move_to_end(code)
                w["touches"] += 1
                return data
            data = compute(code)
            if len(data) <= limit:
                if len(directory) == k:
                    discard()
                directory[code] = data
                w["admissions"] += 1
                charge(data)
            return data

        entry = directory.pop(code, None)
        if entry is None:
            data = compute(code)
        else:
            w["hits"] += 1
            w["touches"] += 1
            if type(entry) is bytes:
                data = entry
                uncharge(data)
            else:
                data = values[entry]
                w["row_reads"] += 1

        # Retire an overwritten witness without refreshing its recency.
        # Evict only a prefix and stop as soon as a seat is available
        # or the witness itself has gone.
        old = codes[row]
        if old is not None:
            w["link_checks"] += 1
            owner = directory.get(old)
            if type(owner) is int and owner == row:
                while parked == k:
                    if discard() == old:
                        break
                else:
                    directory[old] = values[row]
                    charge(values[row])
                    w["demotions"] += 1

        if len(data) <= limit:
            if len(directory) == 2 * k:
                discard()
            if policy == "split" and len(directory) - parked == k:
                directory[code] = data
                charge(data)
            else:
                directory[code] = row
            w["admissions"] += 1
        w["peak_links"] = max(w["peak_links"], len(directory) - parked)
        w["peak_tags"] = max(w["peak_tags"], len(directory))
        if not (0 <= parked <= k and len(directory) <= 2 * k
                and 0 <= len(directory) - parked <= (k if policy == "split" else 2 * k)):
            raise AssertionError("directory limit")
        return data

    for step, frame in enumerate(chain([()], frames)):
        todo = {} if step else range(len(jobs))
        for i, value in frame:
            w["updates"] += 1
            if src[i] != value:
                src[i] = value
                for row in users[i]:
                    w["edges"] += 1
                    todo[row] = None
        for row in todo:
            a, b = jobs[row]
            code = plan.select(src[a], src[b])
            w["selects"] += 1
            if codes[row] != code:
                w["requests"] += 1
                values[row] = fetch(code, row)
                codes[row] = code
        w["output_refs"] += len(jobs)
        yield values.copy()


def aisle_grid():
    # Six loading lanes serve the same 16 demand series in a fixed order.
    qty = [24 + 8 * (i % 11) for i in range(16)]
    sizes = [12, 16, 20] * 2
    initial = qty + sizes
    jobs = [(i, 16 + j) for j in range(6) for i in range(16)]
    frames = []
    for t in range(48):
        i = (7 * t + 3) % 16
        qty[i] = 24 if qty[i] == 104 else qty[i] + 8
        batch = [(i, qty[i])]
        if t % 8 == 7:
            lane = t // 8
            sizes[lane] = 12 if sizes[lane] == 20 else sizes[lane] + 4
            batch.append((16 + lane, sizes[lane]))
        frames.append(batch)
    return initial, jobs, frames


def stream(codes):
    return [codes[0], 8], [(0, 1)], [[(0, x)] for x in codes[1:]]


def cases(k):
    hot = list(range(1, k + 1))
    burst = list(range(1, 2 * k + 1)) + [2 * k + 1] * (2 * k)
    return {
        "aisles": aisle_grid(),
        "ring": stream((hot + [k + 1]) * 6),
        "burst": (burst + [8], [(i, len(burst)) for i in range(len(burst))], []),
        "favorites": stream(hot * 2 + list(range(k + 1, 2 * k + 1)) + hot),
        "unique": stream(list(range(1, 6 * k + 1))),
    }


def rotation():
    # The two-group positive control, relabelled with carton quantities.
    qty = [1 + (i + 1) % 17 for i in range(96)]
    changes = [(i, 1 + i % 17 + 100 * (1 - i // 17 % 2)) for i in range(96)]
    return (qty + [8], [(i, 96) for i in range(96)],
            [changes[i:i + 2] for i in range(0, 96, 2)])


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def events(w):
    return sum(w[x] for x in ("admissions", "evictions", "touches", "protected",
                             "link_stores", "link_drops", "borrowed", "stale", "demotions"))


def metered(counter):
    """Audit calls at the callback boundary as well as inside each evaluator."""
    def watch(fn, name):
        def wrapper(*args):
            counter[name] += 1
            return fn(*args)
        return wrapper

    return Plan(watch(key, "selects"), watch(fill, "prepares"),
                tuple(watch(fn, "stages") for fn in CARTONS.stages))


def test(inputs, target, k=17, limit=512, show=None):
    expected = list(reference(*inputs))
    rows = []
    local = {"direct": k, "lru": k, "lru+1": k + 1, "lru2": 2 * k, "split": k, "flex": k}
    policies = list(local)
    if target is not None:
        policies.extend(("early", "double", "current", "retry", "bounded"))
    for policy in policies:
        calls = Counter()
        plan = metered(calls)
        if policy in local:
            w = Counter()
            mode = "lru" if policy.startswith("lru") else policy
            it = independent(plan, *inputs, mode, local[policy], limit, w)
        else:
            counts = target.Work()
            it = target.outputs(plan, *inputs, method=policy, capacity=k, limit=limit, work=counts)
        saved = []
        for i, want in enumerate(expected):
            got = next(it)
            if policy not in local:
                w = vars(counts)
            require(all(calls[c] == w[c] for c in ("selects", "prepares", "stages")), "callbacks")
            if i == 0:
                setup = w.copy()
            require(type(got) is list and all(type(v) is bytes for v in got)
                    and got == want, (show, policy, i))
            if i % 5 == 0:
                got[:] = [b"caller change"]
                want = [b"caller change"]
            saved.append((got, want))
        end = object()
        require(next(it, end) is end, "extra frame")
        require(len({id(r) for r, _ in saved}) == len(saved), "shared list")
        require(all(r == want for r, want in saved), "old result changed")
        w = Counter(w)
        cap = local.get(policy, 2 * k if policy == "double" else k)
        require(w["prepares"] + w["hits"] == w["requests"], policy)
        require(w["probes"] == (0 if policy == "direct" else w["requests"]), policy)
        require(0 <= w["retained_bytes"] <= w["peak_bytes"] <= cap * min(64, limit), policy)
        require(w["prepared_bytes"] == 32 * w["prepares"], policy)
        require(w["stages"] == 3 * w["prepares"] and w["stage_bytes"] == 160 * w["prepares"],
                policy)
        require(w["output_refs"] == sum(map(len, expected)), policy)
        rows.append((policy, setup, w))
    common = ("index_edges", "updates", "edges", "selects", "requests", "output_refs")
    counts = {name: w for name, _, w in rows}
    require(all(all(w[key] == rows[0][2][key] for key in common) for _, _, w in rows), "discovery")
    preps = {name: w["prepares"] for name, w in counts.items()}
    for name in ("flex", "split"):
        require(preps["lru2"] <= preps[name] <= preps["lru+1"] <= preps["lru"], "LRU bounds")
    if target is not None:
        require(preps["lru"] == preps["early"] and preps["lru2"] == preps["double"], "LRU")
    if show:
        print(show, *(rows[0][2][c] for c in common))
        for name, first, w in rows:
            if name in ("early", "double"):
                continue
            print(f"{name:10}", first["prepares"], w["prepares"], w["probes"],
                  0 if name == "current" else w["link_checks"], events(w), w["peak_bytes"],
                  w["borrowed"] + w["row_reads"], w["stale"], w["bypass"],
                  w["peak_tags"] if name in ("flex", "split") else "-",
                  w["peak_links"] if name in ("flex", "split") else "-")
    return preps


def tiny():
    """Per-request comparison with the recency rank among eligible codes."""
    plan = Plan(lambda q, _: q, lambda q: bytes([q]) * q, ())
    choices = list(product(range(2), range(1, 5)))
    trials = 0
    for edits in product(choices, repeat=3):
        for k, limit, method in product((1, 2), (3, 4), ("split", "flex")):
            w = Counter()
            it = independent(plan, [1, 2], [(0, 0), (1, 1)],
                             [[edit] for edit in edits], method, k, limit, w)
            q = [1, 2]
            recency = [2, 1]
            require(next(it) == [b"\1", b"\2\2"] and w["prepares"] == 2, "initial")
            for row, code in edits:
                changed = q[row] != code
                q[row] = code
                before = w["prepares"]
                require(next(it) == [plan.prepare(x) for x in q], "tiny labels")
                miss = w["prepares"] - before
                if not changed:
                    require(miss == 0, "unchanged")
                elif code > limit:
                    require(miss == 1, "oversize")
                else:
                    rank = recency.index(code) if code in recency else 2 * k
                    require(int(rank >= 2 * k) <= miss <= int(rank >= k + (limit == 4)),
                            (edits, k, limit, method, rank, miss))
                    if code in recency:
                        recency.remove(code)
                    recency.insert(0, code)
            trials += 1
    # With oversize results, the extra guaranteed slot can disappear.
    for method, k, expected in (("flex", 1, 4), ("split", 1, 4), ("lru", 2, 3)):
        w = Counter()
        replies = list(independent(plan, *stream([1, 2, 3, 1]), method, k, 2, w))
        require(w["prepares"] == expected and replies[0] == replies[-1], "mixed sizes")
    return trials


def main(target):
    print("case  setup_edges writes visits selects requests output_refs")
    print("policy  setup_preps preps probes extra_probes events peak_B row_reads stale bypass "
          "peak_tags peak_links")
    counts = test(rotation(), target, show="rotation")
    require((counts["direct"], counts["lru"], counts["flex"]) == (192, 113, 34), "rotation")
    if target is not None:
        require(counts["bounded"] == 34, "rotation bounded")
    for k in (1, 2, 4, 8, 17, 32):
        for name, inputs in cases(k).items():
            if name == "aisles" and k != 17:
                continue
            row = test(inputs, target, k, show=name if k == 17 else None)
            if name == "burst":
                require(row["lru"] == row["flex"] == 2 * k + 1, name)
                if target is not None:
                    require(row["bounded"] == 4 * k and row["retry"] == 2 * k + 1, name)
            if name == "ring":
                require(row["split"] == row["flex"] == k + 1 and row["lru"] == 6 * (k + 1), name)
            if name == "favorites" and k > 1:
                require(row["flex"] == 3 * k, name)
                if target is not None:
                    require(row["bounded"] == 2 * k, name)
    for seed in (1, 2):
        rng = Random(seed)
        for k in (1, 2, 4):
            values = [rng.randrange(-3, 300) for _ in range(9)]
            jobs = [(0, 0), (1, 3), (1, 3)] + [(rng.randrange(9), rng.randrange(9)) for _ in range(12)]
            frames = [[(rng.randrange(9), rng.randrange(-3, 300)) for _ in range(rng.randrange(7))]
                      for _ in range(15)]
            for limit in (0, 63, 64):
                test((values, jobs, frames), target, k, limit)
    test(([], [], [[], []]), target, 1)
    print(tiny(), "tiny recency tests, ordered, mutable and retained replies OK")


if __name__ == "__main__":
    if len(sys.argv) == 2:
        from importlib.util import module_from_spec, spec_from_file_location
        from pathlib import Path

        sys.dont_write_bytecode = True
        spec = spec_from_file_location("reviewed_experiment", Path(sys.argv[1]) / "experiment.py")
        experiment = module_from_spec(spec)
        sys.modules[spec.name] = experiment
        spec.loader.exec_module(experiment)
        main(experiment)
    elif len(sys.argv) == 1:
        main(None)
    else:
        raise SystemExit("usage: independent.py [directory-containing-experiment.py]")
