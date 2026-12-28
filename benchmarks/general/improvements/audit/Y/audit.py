"""Test live-slot notifications and demonstrate dispatch by recipient count."""

import importlib.util
from fractions import Fraction
from itertools import product
import sys


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def start(kind, rule):
    # State plus remaining frame hold, unspent points or physical inventory.
    if kind == "frames":
        return 0, rule[0]
    if kind == "levels":
        return 0, 0
    return 0, rule[1]


def advance(kind, rule, state, balance, amount):
    """Account incrementally without scheduling deadlines or inverting levels."""
    before = state
    notice = None
    if kind == "frames":
        amount %= sum(rule)
        while amount >= balance:
            amount -= balance
            state = (state + 1) % len(rule)
            balance = rule[state]
        balance -= amount
        if state != before:
            notice = state
    elif kind == "levels":
        balance += amount
        earned = []
        while balance >= rule * (state + 1):
            state += 1
            balance -= state * rule
            earned.append(state)
        if earned:
            notice = tuple(earned)
    else:
        usage, _, pack = rule
        balance -= amount * usage
        if balance < 0:
            lots, rest = divmod(-balance, pack)
            if rest:
                lots += 1
            balance += lots * pack
            state += lots
            notice = lots * pack, balance
    return state, balance, notice


def reference(job):
    kind, initial, rows = job
    slots = [[key, rule, 0, *start(kind, rule)] for key, rule in initial]
    events = []
    for row, (amount, edit) in enumerate(rows):
        for slot in slots:
            key, rule, age, state, balance = slot
            state, balance, notice = advance(kind, rule, state, balance, amount)
            slot[2:] = age + amount, state, balance
            if notice is not None:
                events.append((row, key, notice))
        if edit is not None:
            pos, key, rule = edit
            slots[pos] = [key, rule, 0, *start(kind, rule)]
    return tuple(events), tuple((key, age, state) for key, _, age, state, _ in slots)


class Group:
    __slots__ = "origin", "rule", "state", "balance", "positions", "notice"

    def __init__(self, kind, rule, origin):
        self.rule = rule
        self.origin = origin
        self.state, self.balance = start(kind, rule)
        self.positions = []
        self.notice = None


def selective(job):
    """Demonstrate dispatch independently of how groups are scheduled."""
    kind, initial, rows = job
    n = len(initial)
    ids = [None] * n
    owners = [None] * n
    index = [None] * n
    groups = {}
    events = []
    visits = selected = scans = 0
    now = 0

    def join(pos, key, rule):
        group = groups.get((now, rule))
        if group is None:
            group = groups[now, rule] = Group(kind, rule, now)
        ids[pos] = key
        owners[pos] = group
        index[pos] = len(group.positions)
        group.positions.append(pos)

    for pos, (key, rule) in enumerate(initial):
        join(pos, key, rule)

    for row, (amount, edit) in enumerate(rows):
        now += amount
        changed = []
        recipients = 0
        for group in groups.values():
            visits += 1
            group.state, group.balance, group.notice = advance(
                kind, group.rule, group.state, group.balance, amount)
            if group.notice is not None:
                changed.append(group)
                recipients += len(group.positions)
        if recipients:
            if recipients * recipients.bit_length() < n:
                selected += recipients
                ordered = sorted(pos for group in changed for pos in group.positions)
                for pos in ordered:
                    events.append((row, ids[pos], owners[pos].notice))
            else:
                scans += n
                for pos, group in enumerate(owners):
                    if group.notice is not None:
                        events.append((row, ids[pos], group.notice))
        if edit is not None:
            pos, key, rule = edit
            old = owners[pos]
            members = old.positions
            at = index[pos]
            tail = members.pop()
            if at < len(members):
                members[at] = tail
                index[tail] = at
            if not members:
                del groups[old.origin, old.rule]
            join(pos, key, rule)

    final = tuple((key, now - group.origin, group.state)
                  for key, group in zip(ids, owners))
    return (tuple(events), final), (visits, selected, scans)


def same(got, expected, location):
    if type(got) is not type(expected):
        raise AssertionError((location, type(got), type(expected)))
    if type(got) is tuple:
        if len(got) != len(expected):
            raise AssertionError((location, len(got), len(expected)))
        for i, (left, right) in enumerate(zip(got, expected)):
            same(left, right, (location, i))
    elif got != expected:
        raise AssertionError((location, got, expected))


PAIRS = {
    "frames": ((1, 1), (1, 2, 1)),
    "levels": (1, 2),
    "parts": ((3, 0, 2), (2, 2, 4)),
}


def exhaustive(kind):
    rules = PAIRS[kind]
    edits = (None,) + tuple((pos, 41, rule) for pos in (0, 3) for rule in rules)
    actions = tuple(product((0, 1), edits))
    for assignment in product(rules, repeat=4):
        initial = tuple(zip((17, 17, 23, 17), assignment))
        for prefix in product(actions, repeat=2):
            yield kind, initial, prefix + ((3, None), (1, None))


def skew(kind, n, length):
    """Two active singletons and one dormant group, in three domains."""
    if kind == "frames":
        left, right, cold = (1, 1), (1, 1, 1), (1,)
    elif kind == "levels":
        left, right, cold = 1, 2, length * (length + 1) + 1
    else:
        left, right, cold = (1, 0, 1), (2, 0, 2), (1, length, 1)
    initial = [(i, cold) for i in range(n)]
    initial[1] = (1, left)
    initial[-2] = (n - 2, right)
    rows = tuple((2 * j if kind == "levels" else 1, None)
                 for j in range(1, length + 1))
    return kind, tuple(initial), rows


def delayed(kind, first):
    if kind == "frames":
        return first, 3
    if kind == "levels":
        return first
    return 1, first - 1, 300


def stress(kind):
    yield "empty", (kind, (), ((0, None), (123, None)))
    yield "idle", (kind, ((5, PAIRS[kind][0]),), ())
    # Huge integers, exact wraps and multi-step jumps with bounded output.
    big = 10 ** 350
    if kind == "frames":
        rules = ((big, big + 1), (1,), (1, big, 1))
    elif kind == "levels":
        rules = big, big + 1, 2 * big
    else:
        rules = ((big, 0, 3), (big, big, big), (7, 2 * big, 2))
    yield "large", (kind, tuple(enumerate(rules * 3)),
                    ((big, None), (big + 1, (0, 7, rules[1])),
                     (0, (8, 7, rules[1])), (5 * big, None), (1, None)))

    rules = tuple(delayed(kind, 32 + i) for i in range(48))
    start_rows = ((32, None), (1, None))
    # Two sparse wakes can build the heap. Repeatedly reset the same flat
    # slot at the same deadline, spanning a queue rebuild and a later burst.
    flat = tuple(enumerate(rules))
    duplicates = tuple((0, (47, i % 5, delayed(kind, 46))) for i in range(55))
    yield "stale", (kind, flat, start_rows + duplicates + ((46, None), (2, None)))
    # Make equal-deadline duplicates due without forcing a dense rescan.
    yield "equal", (kind, flat, start_rows + tuple(
        (0, (47, i, delayed(kind, 1))) for i in range(7)) + ((1, None), (1, None)))

    # Share and empty a newly created group. Then recycle its index at
    # the same instant as its stale queue entry, with positions out of order.
    packed = tuple(enumerate(rules * 3))
    edits = ((80, 7, 3), (2, 7, 3), (80, 2, 1), (2, 11, 1),
             (80, 3, 1), (27, 4, 3), (9, 5, 3))
    forced = tuple((0, (pos, key, delayed(kind, delay))) for pos, key, delay in edits)
    yield "reuse", (kind, packed, start_rows + forced + ((1, None),) * 7 +
                    ((32, None), (3, None), (0, None)))
    # A sparse heap wake can still have many recipients, including zero frames.
    many = tuple(enumerate(rules * 2 + (rules[3],) * 96))
    yield "expand", (kind, many, start_rows + ((2, None), (1, None), (4, None)))
    # Split a shared group after queue construction, crossing the flat cutoff.
    split = tuple(enumerate(rules * 2))
    yield "flatten", (kind, split, start_rows + ((0, (5, 7, delayed(kind, 4))),
                      (1, None), (2, None), (1, None), (41, None)))
    # A changing minority remains tiny compared with the cold membership.
    _, roster, samples = skew(kind, 72, 20)
    changing = tuple((d, (70 if i % 2 else 1, i % 5, PAIRS[kind][i % 2]))
                     for i, (d, _) in enumerate(samples))
    yield "edits", (kind, roster, changing)


def fractional(original, candidate):
    """The interface says positive frame durations and integral advances."""
    def job(holds, steps):
        return "frames", ((7, holds),), tuple((d, None) for d in steps)

    holds = (0.6, 0.6)
    example = job(holds, (2, 1))
    # Both exact interpretations agree. Using exact holds retains integer
    # progress units and therefore needs no changes to the returned tuples.
    expected = (((0, 7, 1),), ((7, 3, 1),))
    for raw in (tuple(map(Fraction, holds)), (Fraction(3, 5),) * 2):
        exact = job(raw, (2, 1))
        same(reference(exact), expected, "exact remainder simulation")
        same(original.direct(exact), expected, "exact direct")
        same(candidate.improved(exact), expected, "exact deadlines")
        same(selective(exact)[0], expected, "exact dispatch")
    # Deleting either sample, reducing either advance or deleting a hold
    # removes the discrepancy. The single slot cannot be reduced further.
    for smaller in (job(holds, (1,)), job(holds, (2,)), job(holds, (1, 1)),
                    job(holds, (0, 1)), job(holds, (2, 0)), job((0.6,), (2, 1)),
                    ("frames", (), example[2])):
        answer = reference(smaller)
        same(original.direct(smaller), answer, "smaller direct")
        same(candidate.improved(smaller), answer, "smaller deadlines")
    same(reference(example), expected, "fractional remainder simulation")
    same(original.direct(example), expected, "fractional direct")
    same(selective(example)[0], expected, "fractional dispatch")
    got = candidate.improved(example)
    if got != expected:
        print("MISMATCH on positive floating frame durations", example,
              "expected", expected, "received", got, flush=True)
    same(got, expected, "fractional deadlines")


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: audit.py TRIAL_FILE IMPROVED_FILE")
    original = load("original", sys.argv[1])
    candidate = load("candidate", sys.argv[2])
    jobs = events = finals = 0
    saved = []

    def check(label, job, retain=False):
        nonlocal jobs, events, finals
        expected = reference(job)
        demo, counts = selective(job)
        answers = (original.direct(job), candidate.improved(job), demo)
        for method, answer in zip(("direct", "improved", "selective"), answers):
            same(answer, expected, (job[0], label, method))
        if retain:
            saved.append((job, answers))
        jobs += 1
        events += len(expected[0])
        finals += len(expected[1])
        return expected, counts

    for kind in PAIRS:
        for number, job in enumerate(exhaustive(kind)):
            check(number, job)
        for label, job in stress(kind):
            check(label, job, True)
        n = length = 192
        reply, counts = check("skew", skew(kind, n, length), True)
        if counts != (3 * length, 2 * length, 0):
            raise AssertionError((kind, counts))
        sequence = tuple((row, key) for row, key, _ in reply[0])
        same(sequence, tuple(product(range(length), (1, n - 2))), kind)
        # Derived from the packed scan branch. No instrumentation of the target.
        extra = len({row for row, _, value in reply[0] if value == 0})
        if extra != (128 if kind == "frames" else 0):
            raise AssertionError((kind, extra))
        print(kind, "derived projection entries", n * (length + extra),
              "demo group visits, gathered positions, scan positions", counts)

    for job, answers in saved:
        expected = reference(job)
        for answer in answers:
            same(answer, expected, ("saved", job[0]))
    print("PASS", jobs, "integer jobs", events, "events", finals,
          "final slots per method", len(saved) * 3, "saved replies rechecked",
          flush=True)
    fractional(original, candidate)
    print("PASS fractional boundary")


if __name__ == "__main__":
    main()
