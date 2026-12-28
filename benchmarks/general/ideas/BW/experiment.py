"""Profile first hits in blocks, then reuse the original short-circuit primitive."""

from dataclasses import dataclass
from itertools import chain, islice


@dataclass
class Audit:
    width: int = 0
    sampled: int = 0
    hits: int = 0
    extra_calls: int = 0
    validation_bound: int = 0
    reordered: bool = False


def _finish(hit, rules, rows, out):
    for row in rows:
        out.append(hit(row, rules))
    return out


def direct(hit, rules, rows):
    return _finish(hit, rules, rows, [])


def _histogram(hit, blocks, stream, n, out, audit):
    wins = [0] * len(blocks)
    for row in islice(stream, n):
        for i, block in blocks:
            if hit(row, block):
                wins[i] += 1
                out.append(True)
                break
        else:
            out.append(False)

    # A hit in block i saved the rest. A miss needed every block.
    found = sum(wins)
    audit.sampled += n
    audit.hits += found
    audit.extra_calls += (n - found) * (len(blocks) - 1)
    audit.extra_calls += sum(i * w for i, w in enumerate(wins))
    return wins


def _learn(hit, rules, stream, n, width, horizon, price, fixed, out, audit):
    blocks = tuple(enumerate(rules[i:i + width] for i in range(0, len(rules), width)))
    wins = _histogram(hit, blocks, stream, n, out, audit)

    # Exact integer ordering by wins per rule, including any shorter last block.
    scale = width * len(blocks[-1][1])
    order = sorted(blocks, key=lambda p: -wins[p[0]] * (scale // len(p[1])))
    if all(i == j for j, (i, _) in enumerate(order)):
        return rules

    held = _histogram(hit, blocks, stream, n, out, audit)
    offset = 0
    for i, block in order:
        audit.validation_bound += held[i] * (i * width - offset)
        offset += len(block)
    if horizon * audit.validation_bound <= n * (price * audit.extra_calls + fixed):
        return rules
    audit.reordered = True
    return tuple(chain.from_iterable(block for _, block in order))


def scheduled(hit, rules, rows, *, price, fixed, width=None, sample=32):
    """Return all answers and an audit. Budget units are logical rule visits."""
    audit = Audit()
    horizon = len(rows) - 2 * sample
    m = len(rules)
    ceiling = horizon * (m - 1)
    if m <= 1 or horizon <= 0 or ceiling <= fixed:
        return direct(hit, rules, rows), audit
    if width is None:
        # Cap worst-case training charges at 1/8 of the most that could be saved.
        budget = ceiling // 8 - fixed
        if budget < 2 * sample * price:
            return direct(hit, rules, rows), audit
        groups = m if not price else min(m, 1 + budget // (2 * sample * price))
        width = (m + groups - 1) // groups
    if m <= width:
        return direct(hit, rules, rows), audit
    audit.width = width
    out = []
    stream = iter(rows)
    order = _learn(hit, rules, stream, sample, width, horizon, price, fixed, out, audit)
    return _finish(hit, order, stream, out), audit


# Synthetic tasks. Each primitive is paired with a scalar check for auditing.
def missing(row, tests):
    return not all(map(row.__getitem__, tests))


def absent(row, test):
    return not row[test]


def mentioned(row, terms):
    return any(map(row.__contains__, terms))


def _fields(i, ids):
    flags = [True] * 256
    for j in ids:
        flags[2 * j] = False
    flags[1 + 2 * (i % 128)] = False  # An unrelated optional field.
    return tuple(flags)


def _cluster(t):
    if t < 14:
        return (95, 103, 111, 119)
    if t < 23:
        return (125,)
    return (79,) if t < 29 else ()


def example(name, size=1088):
    keys = tuple(f'<{j:03}>' for j in range(128))
    rows = []
    for i in range(size):
        t = (13 * i + i // 32) % 32
        ids = _cluster(t)
        if name == 'routes':
            j = 122 + t % 6 if t < 18 else 38
            rows.append((keys[j] if t < 24 else '<other>') + str(i))
        elif name == 'topics':
            # A popular topic can also appear on a less common early hit.
            if 23 <= t < 27:
                ids += (95,)
            rows.append('paragraph ' + str(i) + ' ' * 96 + ' '.join(keys[j] for j in ids))
        else:
            if name == 'miss':
                ids = ()
            if (name == 'shift' and i >= 32) or (name == 'late' and i >= 64):
                ids = (0,)
            rows.append(_fields(i, ids))
    if name == 'routes':
        return str.startswith, str.startswith, keys, rows
    if name == 'topics':
        return mentioned, str.__contains__, keys, rows
    return missing, absent, tuple(range(0, 256, 2)), rows


class Meter:
    """Count primitive invocations and verify their logical short-circuit paths."""

    def __init__(self, hit, check):
        self.hit = hit
        self.check = check
        self.calls = self.visits = 0

    def __call__(self, row, tests):
        actual = self.hit(row, tests)
        self.calls += 1
        for test in tests:
            self.visits += 1
            if self.check(row, test):
                assert actual is True
                break
        else:
            assert actual is False
        return actual


def trial(name, width=8, size=1088, price=0, fixed=0):
    hit, check, rules, rows = example(name, size)
    before, after = Meter(hit, check), Meter(hit, check)
    expected = direct(before, rules, rows)
    answers, audit = scheduled(after, rules, rows, width=width, price=price, fixed=fixed)
    assert answers == expected
    assert before.calls == size and after.calls == size + audit.extra_calls
    print(name, width, size, price, fixed, before.visits, after.visits, audit)


def popularity_trial():
    """Alternative ranking by marginal block hits on the first 32 rows."""
    hit, check, rules, rows = example('fields')
    meter = Meter(hit, check)
    blocks = [rules[i:i + 8] for i in range(0, len(rules), 8)]
    counts = [0] * len(blocks)
    out = []
    stream = iter(rows)
    for row in islice(stream, 32):
        seen = False
        for i, block in enumerate(blocks):
            if meter(row, block):
                counts[i] += 1
                seen = True
        out.append(seen)
    indices = sorted(range(len(blocks)), key=counts.__getitem__, reverse=True)
    order = tuple(chain.from_iterable(blocks[i] for i in indices))
    assert _finish(meter, order, stream, out) == direct(hit, rules, rows)
    print('marginal fields', len(rows), meter.visits, meter.calls - len(rows))


if __name__ == '__main__':
    print('task width rows price fixed direct-visits scheduled-visits audit')
    for w in (1, 4, 8, 16, 32, 64, 128):
        trial('fields', w)
    for case in ('routes', 'topics', 'miss', 'shift', 'late'):
        trial(case)
    trial('fields', price=128, fixed=2048)
    for x in (16, 128, 256):
        trial('fields', width=None, price=x, fixed=2048)
    trial('routes', width=None, price=128, fixed=2048)
    trial('fields', width=None, size=72, price=128, fixed=2048)
    popularity_trial()
