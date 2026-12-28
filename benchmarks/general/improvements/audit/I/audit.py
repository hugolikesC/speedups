"""Independent checks for approval streams with unequal validation costs."""

from collections import OrderedDict
from importlib.util import module_from_spec, spec_from_file_location
from itertools import accumulate
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ValueError("expected a reviewed Python source file")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def valid(op, value):
    if op == "board":
        for line in value:
            # Preserve one character per byte, including CR, LF and tab.
            if isinstance(line, bytes):
                line = line.decode("latin-1")
            width = column = 0
            for char in line:
                step = 8 - column % 8 if char == "\t" else 1
                width += step
                column = 0 if char in "\r\n" else column + step
            if width > 56:
                return False
        return True
    if op == "stock":
        opening, changes = value
        return min(accumulate(changes, initial=opening)) >= 0
    if op == "ink":
        return 4 * sum(dot != 35 for dot in value) >= len(value)
    if op == "label":
        return len(value) != 0
    raise ValueError(op)


def reference(payload):
    op, initial, edits = payload
    current = list(initial)
    answers = []
    for step in range(len(edits) + 1):
        if step:
            key, value = edits[step - 1]
            current[key] = value
        failures = sum(not valid(op, item) for item in current)
        answers.append(failures == 0)
    return tuple(answers)


def compatible_fits(page):
    """Keep the row bound for plain text and the original rule elsewhere."""
    for row in page:
        if type(row) is str:
            if len(row) > 56:
                return False
            if len(row) + 7 * row.count("\t") <= 56:
                continue
        if len(row.expandtabs(8)) > 56:
            return False
    return True


def funded(check, bound, initial, edits):
    """One optional check per retry, paid for by past failed retries.

    check returns a truth value and a positive work count. bound returns
    an upper bound in the same units without running the check.
    """
    pending = OrderedDict()
    unread = iter(enumerate(initial))

    def take():
        pair = next(unread, None)
        if pair is not None:
            k, value = pair
            return k, pending.pop(k, value)
        if pending:
            return pending.popitem(last=False)
        return None

    def scan():
        while (pair := take()) is not None:
            k, value = pair
            if not check(value)[0]:
                return k
        return None

    failed = scan()
    credit = 0
    answers = [failed is None]
    for key, value in edits:
        if failed is None:
            if not check(value)[0]:
                failed = key
        elif key != failed:
            pending[key] = value
        else:
            other = take() if credit else None
            if other is not None:
                k, candidate = other
                if bound(candidate) > credit:
                    # Keep the unaffordable value current, behind its peers.
                    pending[k] = candidate
                else:
                    passed, cost = check(candidate)
                    credit -= cost
                    if not passed:
                        pending[key] = value
                        failed, credit = k, 0
                        answers.append(False)
                        continue
            passed, cost = check(value)
            if passed:
                failed, credit = scan(), 0
            else:
                credit += cost
        answers.append(failed is None)
    return tuple(answers)


def stock_cost(plan):
    """Number of balance comparisons through the first negative prefix."""
    opening, changes = plan
    for cost, balance in enumerate(accumulate(changes, initial=opening), 1):
        if balance < 0:
            return False, cost
    return True, cost


def counted(payload, policy):
    """Replay tagged versions in the generic policy, checking freshness."""
    op, initial, edits = payload
    live = list(range(len(initial)))
    tested = set()
    total = 0
    start = tuple((k, k, v) for k, v in enumerate(initial))

    def stream():
        for version, (k, value) in enumerate(edits, len(start)):
            live[k] = version
            yield k, (k, version, value)

    def check(item):
        nonlocal total
        k, version, value = item
        if live[k] != version or version in tested:
            raise AssertionError(("stale or repeated check", k, version, live[k]))
        tested.add(version)
        result = stock_cost(value) if op == "stock" else (valid(op, value), 1)
        total += result[1]
        return result

    def bound(item):
        return 1 + len(item[2][1]) if op == "stock" else 1

    if policy is funded:
        answer = funded(check, bound, start, stream())
    else:
        answer = policy(lambda item: check(item)[0], start, stream())
    return answer, (len(tested), total)


def direct_cost(payload):
    """Independently count the original stock scan through its first failure."""
    _, initial, edits = payload
    current = list(initial)
    checks = work = 0
    for step in range(len(edits) + 1):
        if step:
            key, value = edits[step - 1]
            current[key] = value
        for plan in current:
            passed, cost = stock_cost(plan)
            checks += 1
            work += cost
            if not passed:
                break
    return checks, work


def verify(label, answer, expected):
    if type(answer) is not tuple or any(type(x) is not bool for x in answer):
        raise AssertionError((label, "expected a tuple of plain Booleans", answer))
    if answer != expected:
        raise AssertionError((label, "expected", expected, "received", answer))


def run_case(payload, original, candidate, saved):
    expected = reference(payload)
    replies = [("direct", original.direct(payload)),
               ("improved", candidate.improved(payload))]
    baseline = None
    if payload[0] != "label":
        reply, baseline = counted(payload, candidate.approvals)
        replies.append(("tagged approvals", reply))
    if payload[0] == "board":
        replies.append(("compatible", candidate.approvals(compatible_fits, *payload[1:])))
    reply, alternative = counted(payload, funded)
    replies.append(("funded", reply))
    for label, answer in replies:
        verify(label, answer, expected)
        saved.append((label, answer, expected))
    return expected, baseline, alternative


def byte_boards():
    # The smallest structural counterexample comes first. Removing the row
    # leaves an empty page, already covered by the ordinary boundary tests.
    yield "board", ((b"",),), ()
    yield "board", ((b"\t" * 8,),), ()
    yield "board", (("ok",),), ((0, (b"08:15\tBay 3\tWest",)),)
    yield "board", ((b"x" * 57,),), ((0, (b"y" * 58,)),)
    yield "board", ((b"x" * 57,), (b"\xff" * 46 + b"\r\t!",)), ((0, ("ok",)),)


def text_twin(payload):
    def page(rows):
        return tuple(s.decode("latin-1") if isinstance(s, bytes) else s for s in rows)

    op, initial, edits = payload
    return op, tuple(map(page, initial)), tuple((k, page(p)) for k, p in edits)


def check_compatibility(payload, expected, original, candidate, saved):
    verify("byte counterpart", reference(payload), expected)
    for name, method in (("direct", original.direct), ("strong", original.strong),
                         ("optimized", original.optimized)):
        answer = method(payload)
        verify(name, answer, expected)
        saved.append((name, answer, expected))
    answer = candidate.approvals(compatible_fits, *payload[1:])
    verify("compatible", answer, expected)
    saved.append(("compatible", answer, expected))
    try:
        answer = candidate.improved(payload)
        verify("improved", answer, expected)
    except Exception as exc:
        # Finish checking retained replies and every other case before
        # returning a nonzero status with all the failing payloads.
        return payload, expected, type(exc).__name__, str(exc)
    saved.append(("improved", answer, expected))
    return None


def boundaries():
    yield "board", ((),), ()
    large = 10 ** 80
    values = {
        "board": ((), ("",), ("\t" * 7,), ("\t" * 7 + "x",),
                  ("a" * 55 + "\t",), ("a" * 56 + "\t",),
                  ("a" * 46 + "\r\t!",), ("a" * 47 + "\n\t!",),
                  ("ok", "界" * 56), ("ok", "é" * 57)),
        "ink": (b"", b"#", b"...", b"###.", b"###.#", b"\0###", b"####.."),
        "stock": ((0, ()), (-1, (large,)), (large, (-large, 0)),
                  (large, (-large - 1, 2)), (0, (2, -3, 4)), (0, (1, -1))),
        "label": ("", " ", "", "0", "a", "\0", "", "修"),
    }
    for op, items in values.items():
        yield op, (), ()
        yield op, (items[0],), tuple((0, x) for x in items + items[::-1])
        yield op, items, tuple((k, items[0]) for k in reversed(range(len(items))))


def histories():
    # All truth assignments for three initial values and seven replacements.
    # Relabel positions and use different concrete rules for the same history.
    keys = (1, 0, 2, 1, 0, 0, 2)
    rules = (
        ("stock", (0, 1, 2), ((2, (-3, 1)), (3, (-3, 1)))),
        ("board", (2, 0, 1), (("\t" * 7 + "x",), ("x" * 55 + "\t",))),
        ("ink", (1, 2, 0), (b"####.", b"###.")),
        ("label", (2, 1, 0), ("", "present")),
    )
    for mask in range(1 << (3 + len(keys))):
        for op, order, values in rules:
            initial = [None] * 3
            for i, key in enumerate(order):
                initial[key] = values[(mask >> i) & 1]
            edits = [(order[k], values[(mask >> i) & 1]) for i, k in enumerate(keys, 3)]
            edits.extend((order[k], values[1]) for k in (1, 2, 0))
            yield mask, (op, tuple(initial), tuple(edits))


def stress(retries, length):
    # Different versions fail on the last change. Lightweight replacements
    # at the end force every hidden dependency to be resolved.
    def slow(i):
        return (i, (0,) * (length - 1) + (-i - 1,))

    def cheap(i):
        return i, ()

    finish = ((0, cheap(10)), (1, cheap(11)))
    attempts = tuple((0, slow(i)) for i in range(1, retries + 1))
    yield "unread", ("stock", (slow(0), cheap(1), cheap(-1)),
                     attempts + ((0, cheap(10)), (2, cheap(11))))
    warm = ((0, slow(retries + 1)), (1, cheap(2)),
            (0, slow(retries + 2)), (0, slow(retries + 3)), (1, cheap(-1)))
    yield "late", ("stock", (cheap(0), cheap(1)), warm + attempts + finish)
    yield "overwritten", ("stock", (cheap(-1), (0, (1,) * length)),
                          ((0, cheap(-2)), (0, cheap(-3)), (1, cheap(1)), (0, cheap(2))))
    early = (1, (-1, -1) + (0,) * length)
    yield "loose bound", ("stock", (cheap(-1), early),
                          tuple((0, cheap(-2 - i)) for i in range(retries)) + finish)


def main(paths):
    if len(paths) != 2:
        raise SystemExit("usage: audit.py TRIAL.py IMPROVED.py")
    original = load("test_original", paths[0])
    candidate = load("test_candidate", paths[1])
    saved = []
    jobs = 0

    def exercise(payload):
        nonlocal jobs
        jobs += 1
        try:
            return run_case(payload, original, candidate, saved)
        except Exception as error:
            raise AssertionError(("case", jobs, payload)) from error

    for payload in boundaries():
        exercise(payload)
    previous_mask = None
    for mask, payload in histories():
        answer, _, _ = exercise(payload)
        if previous_mask == mask and answer != invariant:
            raise AssertionError(("renaming changed approval", mask, payload))
        invariant, previous_mask = answer, mask

    print("family, retry parameter, length parameter, direct, two generations, funded")
    print("Each pair counts versions checked and balance comparisons.")
    for retries, length in ((3, 8), (8, 32), (32, 256)):
        for family, payload in stress(retries, length):
            answer, baseline, alternative = exercise(payload)
            if not answer[-1]:
                raise AssertionError(("missing final approval", family))
            print(family, retries, length, direct_cost(payload), baseline, alternative)
    mismatches = []
    for payload in byte_boards():
        expected, _, _ = exercise(text_twin(payload))
        failure = check_compatibility(payload, expected, original, candidate, saved)
        jobs += 1
        if failure is not None:
            mismatches.append(failure)
    for label, answer, expected in saved:
        verify(label, answer, expected)
    print(f"Checked {jobs} jobs and rechecked {len(saved)} retained replies.")
    if mismatches:
        for payload, expected, name, message in mismatches:
            print(f"MISMATCH {payload!r} expected {expected!r}, got {name}({message!r})")
        raise SystemExit(f"MISMATCH on {len(mismatches)} of {jobs} jobs")
    print("PASS")


if __name__ == "__main__":
    main(sys.argv[1:])
