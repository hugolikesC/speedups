"""Generated edits to a backup policy editor and a build queue."""

import json
from random import Random


def _headroom(dataset, read):
    """Return remaining space in MiB, an editor diagnostic, or None if paused."""
    root = "dataset/" + dataset + "/"
    if read(root + "enabled") != 1:
        return None
    raw = read(root + "policy")
    if raw is None:
        profile = read(root + "profile")
        if type(profile) is not str:
            return "missing policy"
        raw = read("preset/" + profile)
    if raw is None:
        return "missing policy"
    if type(raw) is not str:
        return "invalid policy"
    try:
        policy = json.loads(raw)
    except (ValueError, RecursionError):
        return "invalid policy"
    if type(policy) is not dict:
        return "invalid policy"
    days, copies, tier = policy.get("days"), policy.get("copies"), policy.get("tier")
    if not (type(days) is int and 1 <= days <= 3650 and
            type(copies) is int and 1 <= copies <= 5 and type(tier) is str):
        return "invalid policy"
    quota = read("limit/" + tier)
    daily = read(root + "daily_mib")
    if type(quota) is not int or quota < 0 or type(daily) is not int or daily < 0:
        return "missing capacity"
    return quota - daily * days * copies


def _retention(rng):
    defaults = (
        ("short", 7, 1, "local"),
        ("standard", 14, 2, "regional"),
        ("extended", 30, 2, "regional"),
        ("records", 90, 3, "archive"),
    )
    profiles = [p[0] for p in defaults]
    tiers = ("local", "regional", "archive")
    datasets = [f"feed-{i:02}" for i in range(40)]

    def policy(days, copies, tier):
        return json.dumps({"days": days, "copies": copies, "tier": tier})

    initial = {"limit/local": 4096, "limit/regional": 16384, "limit/archive": 65536}
    for name, days, copies, tier in defaults:
        initial["preset/" + name] = policy(days, copies, tier)
    editable = []
    for i, dataset in enumerate(datasets):
        root = "dataset/" + dataset + "/"
        initial[root + "enabled"] = int(i % 13 != 0)
        initial[root + "daily_mib"] = rng.randint(25, 900)
        initial[root + "profile"] = profiles[i % len(profiles)]
        if i % 11 == 0:
            initial[root + "policy"] = policy(21, 2, "regional")
        elif initial[root + "enabled"]:
            editable.append(dataset)

    frames = [({}, datasets.copy())]
    for dataset in rng.sample(editable, 5):
        root = "dataset/" + dataset + "/"
        profile = rng.choice([p for p in profiles if p != initial[root + "profile"]])
        tier = rng.choice(tiers)
        days = rng.randint(10, 45)
        daily = rng.randint(50, 1050)
        # The dashboard and the open detail pane both request the selected row.
        view = datasets + [dataset]
        frames.extend([
            ({root + "daily_mib": daily}, view.copy()),
            ({root + "policy": '{"days":'}, [dataset]),
            ({root + "policy": policy(days, 2, tier)}, view.copy()),
            ({root + "profile": profile, root + "daily_mib": daily}, view.copy()),
            ({"preset/" + profile: policy(days + 7, 1, tier)}, view.copy()),
            ({root + "policy": None}, view.copy()),
            ({root + "enabled": 0}, view.copy()),
            ({"limit/" + tier: rng.randint(8, 64) * 1024}, []),
            ({root + "enabled": 1, root + "policy": None}, datasets.copy()),
        ])
    return initial, frames


def _eligible(job, read):
    """Check readiness before any of this tick's runner slots are assigned."""
    pool = read("pool/" + job)
    if type(pool) is not str:
        return False
    free = read("free/" + pool)
    if type(free) is not int or free < 1:
        return False
    needs = read("needs/" + job)
    if type(needs) is not str:
        return False
    for prerequisite in needs.split():
        if read("built/" + prerequisite) != 1:
            return False
    return True


def _build(rng):
    capacity = {"linux": 3, "mac": 2, "windows": 2}
    initial = {"free/" + pool: slots for pool, slots in capacity.items()}
    pending, previous = [], []
    pools, parents, duration = {}, {}, {}
    for stage in range(8):
        jobs = [f"stage{stage}-unit{i:02}" for i in range(24)]
        for job in jobs:
            pools[job] = rng.choice(tuple(capacity))
            parents[job] = rng.sample(previous, rng.randint(1, 3)) if previous else []
            duration[job] = rng.randint(1, 5)
            initial["pool/" + job] = pools[job]
            initial["needs/" + job] = " ".join(parents[job])
        pending.extend(jobs)
        previous = jobs

    # Simulate dispatch separately from the query. A slot is consumed only
    # after the readiness pass. Several candidates may compete for one slot.
    running, done, frames = {}, set(), []
    tick = 0
    while pending or running:
        finished = [job for job, end in running.items() if end == tick]
        for job in finished:
            del running[job]
        done.update(finished)
        free = capacity.copy()
        for job in running:
            free[pools[job]] -= 1
        delta = {"built/" + job: 1 for job in finished}
        delta.update({"free/" + pool: count for pool, count in free.items()})
        frames.append((delta, pending.copy()))

        waiting = []
        for job in pending:
            pool = pools[job]
            if free[pool] and done.issuperset(parents[job]):
                running[job] = tick + duration[job]
                free[pool] -= 1
            else:
                waiting.append(job)
        pending = waiting
        tick += 1
    return initial, frames


def cases(seed):
    """Yield two fresh materialized edit streams in a fixed order."""
    rng = Random(seed)
    yield "c-retention", _headroom, *_retention(rng)
    yield "c-build-gates", _eligible, *_build(rng)
