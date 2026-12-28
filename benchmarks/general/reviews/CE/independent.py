"""Independent three-probe planner and differential checks for build routing."""

from collections import Counter
import sys


# Bit w denotes hypothetical vector w. These masks partition the eight vectors.
_TRUE = (0b10101010, 0b11001100, 0b11110000)


def _choose(mask, labels, groups, reads, prices, memo, stats):
    stats["memo_queries"] += 1
    if mask in memo:
        return memo[mask]
    stats["states"] += 1
    label = labels[(mask & -mask).bit_length() - 1]
    if mask & groups[label] == mask:
        answer = (0, label)
    else:
        answer = None
        for i, price in enumerate(prices):
            stats["candidates"] += 1
            high = mask & _TRUE[i]
            if not high or high == mask or mask & reads[i] != mask:
                continue
            stats["splits"] += 1
            a, low_plan = _choose(mask ^ high, labels, groups, reads, prices, memo, stats)
            b, high_plan = _choose(high, labels, groups, reads, prices, memo, stats)
            cost = price * mask.bit_count() + a + b
            if answer is None or cost < answer[0]:
                answer = (cost, (i, low_plan, high_plan))
    memo[mask] = answer
    return answer


def _learn(context, policy, prices, stats):
    stats["builds"] += 1
    groups, labels, reads = {}, [], [0] * len(prices)
    for w in range(1 << len(prices)):
        def ask(i):
            stats["sim_asks"] += 1
            reads[i] |= 1 << w
            return bool(w & (1 << i))

        label = policy(context, ask)
        stats["sim_runs"] += 1
        labels.append(label)
        groups[label] = groups.get(label, 0) | (1 << w)
    cost, plan = _choose((1 << len(labels)) - 1, labels, groups, reads, prices, {}, stats)
    if cost == sum(p * r.bit_count() for p, r in zip(prices, reads)):
        stats["declined"] += 1
        return None
    return plan


def run(rows, tests, policy, prices=None):
    """Use direct evaluation or pass one positive work estimate per test."""
    if prices is not None:
        assert 1 <= len(prices) == len(tests) <= 3 and min(prices) > 0
    cache, output, stats = {}, [], Counter()
    for context, row in rows:
        plan = None
        if prices is not None:
            stats["lookups"] += 1
            entry = cache.get(context)
            if entry is None and len(cache) < 16:
                entry = cache[context] = [0, None]
                stats["inserts"] += 1
            if entry is not None:
                if entry[0] < 5:
                    stats["updates"] += 1
                    entry[0] += 1
                    if entry[0] == 5:
                        entry[1] = _learn(context, policy, prices, stats)
                plan = entry[1]
        if plan is None:
            answers = {}

            def ask(i):
                stats["live_asks"] += 1
                if i not in answers:
                    answers[i] = tests[i](row)
                return answers[i]

            stats["live_runs"] += 1
            output.append(policy(context, ask))
            stats["real"] += len(answers)
        else:
            stats["planned"] += 1
            while type(plan) is tuple:
                i, low, high = plan
                stats["steps"] += 1
                stats["real"] += 1
                plan = high if tests[i](row) else low
            output.append(plan)
    return output, stats


def eager(profile, ask):
    legacy, current = ask(1), ask(2)
    return profile if (current if ask(0) else legacy) else -1


def select(profile, ask):
    return profile if ask(2 if ask(0) else 1) else -1


def agreement(profile, ask):
    legacy, current = ask(1), ask(2)
    ok = legacy if legacy == current or not ask(0) else current
    return profile if ok else -1


def _rows(contexts, vectors, widths):
    for j, profile in enumerate(contexts):
        bits = vectors[j % len(vectors)]
        # Required runtime levels in dependencies, free slots in two worker pools.
        parts = []
        for i, width in enumerate(widths):
            limit = (11, 4, 4)[i]
            values = [limit - 1] * width
            if bits & (1 << i):
                values[(j * 7 + i) % width] = limit
            parts.append(tuple(values))
        yield profile, (j, tuple(parts))


def _observe(method, rows, policy, *args):
    masks = [0] * len(rows)
    visits = 0

    def test(i, row):
        nonlocal visits
        j, parts = row
        assert not masks[j] & (1 << i)
        masks[j] |= 1 << i
        visits += len(parts[i])
        return max(parts[i]) >= (11, 4, 4)[i]

    tests = tuple(lambda row, i=i: test(i, row) for i in range(3))
    result, stats = method(rows, tests, policy, *args)
    assert len(result) == len(rows) and all(type(v) is int for v in result)
    assert stats["real"] == sum(mask.bit_count() for mask in masks)
    return result, masks, visits, stats


def demo(reference=None):
    saved = []
    for case, policy, width, vectors, contexts in (
        ("short-manifest", eager, 1, (0, 2, 5, 7, 1, 3, 4, 6), [1] * 260),
        ("balanced", eager, 256, (0, 2, 5, 7, 1, 3, 4, 6), [2] * 260),
        ("agree", eager, 256, (0, 1, 6, 7), [3] * 260),
        ("disagree", eager, 17, (2, 3, 4, 5), [4] * 260),
        ("already-lazy", select, 256, (0, 1, 6, 7), [5] * 260),
        ("crowded", eager, 256, (0, 1, 6, 7), list(range(16)) + [22] * 260),
        ("brief", eager, 17, (0, 2, 5, 7, 1), list(range(16)) * 5),
    ):
        prices = (width, 8, 8)
        rows = tuple(_rows(contexts, vectors, prices))
        expected, allowed, _, _ = _observe(run, rows, policy)
        print(case, len(rows), "rows")
        for name, target, args in (
            ("direct", policy, ()), ("selector", select, ()),
            ("agreement", agreement, ()), ("uniform", policy, ((1, 1, 1),)),
            ("priced", policy, (prices,)),
        ):
            result, masks, visits, stats = _observe(run, rows, target, *args)
            assert result == expected
            saved.append((result, tuple(expected)))
            if args:
                assert all(m & a == m for m, a in zip(masks, allowed))
            if name == "uniform" and reference is not None:
                ref, trace, work, counts = _observe(reference, rows, policy)
                assert ref == result and trace == masks and work == visits
                saved.append((ref, tuple(expected)))
                for field in ("real", "live_runs", "live_asks", "planned", "steps",
                              "builds", "declined", "sim_runs", "sim_asks", "states",
                              "splits", "lookups", "updates", "inserts"):
                    assert stats[field] == counts[field]
                print("reference", visits, dict(counts))
            print(name, visits, dict(stats))
        del rows
    assert all(tuple(output) == snapshot for output, snapshot in saved)
    print("Ordered and retained replies passed.", len(saved), "batches.")


if __name__ == "__main__":
    if "--compare" in sys.argv:
        from experiment import transform
        demo(transform)
    else:
        demo()
