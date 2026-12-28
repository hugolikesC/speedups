"""Check replies, per-row probe containment and constrained optimality."""

from experiment import direct, transform


def observe(run, rows, width, policy):
    masks = [0] * len(rows)

    def probe(data, bit):
        index, bits = data
        assert not masks[index] & bit
        masks[index] |= bit
        return bool(bits & bit)

    tests = tuple(lambda data, bit=1 << i: probe(data, bit) for i in range(width))
    indexed = [(key, (i, w)) for i, (key, w) in enumerate(rows)]
    out, stats = run(indexed, tests, policy)
    assert stats["real"] == sum(m.bit_count() for m in masks)
    assert len(out) == len(rows) and all(type(v) is int for v in out)
    return out, masks, stats


def compare(rows, width, policy):
    expected, allowed, _ = observe(direct, rows, width, policy)
    got, used, stats = observe(transform, rows, width, policy)
    assert got == expected
    assert all((a & b) == b for a, b in zip(allowed, used))
    return expected, allowed, used, stats


def optimum(labels, allowed):
    # With three bits, the root and one second choice per branch specify
    # every query order. Stop as soon as the label is fixed.
    best = 25
    for root in (1, 2, 4):
        rest = (1, 2, 4)
        for zero in rest:
            for one in rest:
                if root in (zero, one):
                    continue
                total = 0
                for w in range(8):
                    second = one if w & root else zero
                    known = 0
                    for bit in (root, second, 7 ^ root ^ second):
                        if all(labels[t] == labels[w] for t in range(8)
                               if (t ^ w) & known == 0):
                            break
                        known |= bit
                    if known & ~allowed[w]:
                        break
                    total += known.bit_count()
                else:
                    best = min(total, best)
    return best


def full(code, ask):
    w = int(ask(0)) + 2 * ask(1) + 4 * ask(2)
    return (code >> w) & 1


def branching(code, ask):
    # Repeated reads, both branches short-circuit on different features.
    if ask(0):
        branch = 1 + 2 * ask(1)
        if branch == 3:
            branch += 4 * ask(2)
    else:
        branch = 4 * ask(2)
        if branch == 0:
            branch += 2 * ask(1)
    assert ask(0) == bool(branch & 1)
    return -7 if (code >> branch) & 1 else 12


def main():
    for policy in (full, branching):
        for code in range(256):
            rows = [(code, i % 8) for i in range(12)]
            out, allowed, used, stats = compare(rows, 3, policy)
            assert stats["builds"] == 1
            assert sum(m.bit_count() for m in used[4:]) == optimum(out[4:], allowed[4:])
    for width in (0, 1, 2, 3, 4):
        def policy(key, ask):
            return int(sum(ask(i) for i in range(width)) >= key)

        rows = [(k, w) for w in range(16) for k in range(18)]
        _, _, _, stats = compare(rows, width, policy)
        assert stats["builds"] == (16 if 1 <= width <= 3 else 0)
    compare([], 3, full)
    print("OK")


if __name__ == "__main__":
    main()
