"""Ordered conjunctive queries with a fixed plan per batch."""

from bisect import bisect_left


def _groups(checks, rules):
    # Partition nonempty rules by the value of their leading requirement.
    # Within a partition, one occurrence of a test covers all its users.
    always = 0
    partitions = {}
    for pos, rule in enumerate(rules):
        mark = 1 << (8 * pos)
        if not rule:
            always |= mark
            continue
        lead = checks[rule[0]]
        bucket = partitions.get(lead)
        if bucket is None:
            bucket = partitions[lead] = [0, {}]
        bucket[0] |= mark
        rejected = bucket[1]
        for index in rule[1:]:
            key = checks[index]
            if key != lead:
                rejected[key] = rejected.get(key, 0) | mark

    plan = []
    for lead, (members, rejected) in partitions.items():
        # Keep the members that do not require the failed test.
        tails = tuple((key, members ^ mask) for key, mask in rejected.items())
        plan.append((lead, members, tails))
    return always, plan


def _search(checks, rules, records):
    always, plan = _groups(checks, rules)
    width = len(rules)
    result = []
    for report in records:
        matched = always
        for lead, members, tails in plan:
            if lead in report:
                for phrase, keep in tails:
                    if phrase not in report:
                        members &= keep
                matched |= members
        result.append(matched.to_bytes(width, "little"))
    return tuple(result)


def _calendar(checks, rules, records):
    always, plan = _groups(checks, rules)
    width = len(rules)
    result = []
    for times in records:
        n = len(times)
        matched = always
        for (start, stop), members, tails in plan:
            p = bisect_left(times, start)
            if p == n or times[p] >= stop:
                for (a, b), keep in tails:
                    p = bisect_left(times, a)
                    if p < n and times[p] < b:
                        members &= keep
                matched |= members
        result.append(matched.to_bytes(width, "little"))
    return tuple(result)


def _kits(checks, rules, records):
    # Integer comparisons are cheap. Aggregate violations without checking
    # current survivors or traversing a second level of the plan.
    masks = [0] * len(checks)
    for pos, rule in enumerate(rules):
        mark = 1 << (8 * pos)
        for key in rule:
            masks[key] |= mark
    tests = [(part, needed, masks[i]) for i, (part, needed) in enumerate(checks)
             if masks[i]]
    width = len(rules)
    yes = b"\1" * width
    full = int.from_bytes(yes, "little")
    result = []
    for stock in records:
        rejected = 0
        for part, needed, affected in tests:
            if stock[part] < needed:
                rejected |= affected
        result.append(yes if not rejected else (full ^ rejected).to_bytes(width, "little"))
    return tuple(result)


def competitor(payload):
    kind, checks, rules, records = payload
    if not records:
        return ()
    if kind == "search":
        return _search(checks, rules, records)
    if kind == "calendar":
        return _calendar(checks, rules, records)
    if kind == "kits":
        return _kits(checks, rules, records)
    raise ValueError(kind)
