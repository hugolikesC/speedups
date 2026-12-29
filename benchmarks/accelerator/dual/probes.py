"""Deterministic two-stage conformance probes. No timers, applications or imports of entries."""
import sys

CASES = (
    "empty", "singleton", "short", "repeated", "projection", "distinct", "late-input",
    "late-projection", "alternating", "rollover", "colliding-input", "colliding-projection",
    "unicode", "bytes-text", "numeric", "mixed-projection", "ineligible-input",
    "ineligible-projection", "late-mixed", "int-subclass", "str-subclass", "bytes-subclass",
    "unhashable", "opaque-projection", "answers", "prepare-key", "finish-key",
    "prepare-error", "finish-error", "stop-prepare", "stop-finish", "late-stop-prepare",
    "late-stop-finish", "recovery",
)
FAILURES = ("touched", "foreign", "continued", "raised", "error", "order", "extra",
            "container", "length", "type", "value")


def _key(value):
    # The observer identifies opaque arguments by reference, never touching their methods.
    # Prefixes keep text and bytes separate even under -bb.
    kind = type(value)
    if kind is int:
        return 0, value
    if kind is str:
        return 1, value
    if kind is bytes:
        return 2, value
    return 3, id(value)


def _examples(touched):
    def forbidden(*args, **kwargs):
        touched.append(True)
        raise AssertionError

    class HostileType(type):
        __hash__ = __eq__ = __ne__ = forbidden

    class Opaque(metaclass=HostileType):
        __slots__ = ()
        __hash__ = __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden
        __repr__ = __str__ = __bool__ = __bytes__ = __format__ = __int__ = forbidden
        __len__ = __iter__ = __getitem__ = __index__ = __getattribute__ = forbidden

    class Unhashable(Opaque):
        __slots__ = ()
        __hash__ = None

    class Number(int):
        __eq__ = __hash__ = __int__ = __index__ = forbidden

    class Text(str):
        __eq__ = __hash__ = __len__ = __str__ = forbidden

    class Binary(bytes):
        __eq__ = __hash__ = __len__ = __bytes__ = forbidden

    class Halt(StopIteration):
        pass

    seq = tuple(range(8209))
    same = (4, 9, 4, 2, 0, 9, 3, 2) * 32
    shift = seq[:2112] + (-2, -1, -2, -3) * 528
    alternate = tuple(i if i // 128 % 2 else -(i % 5) - 1 for i in range(2048))
    collisions = ((-1, -2, 1 << 500, -(1 << 500)) +
                  tuple(i * sys.hash_info.modulus for i in range(-12, 13))) * 11
    texts = tuple(s.encode("utf8", "surrogatepass").decode("utf8", "surrogatepass")
                  for s in ("é", "e\u0301", "A\0B", "\ud800", "🙂", "long value") * 49)
    numeric = (0, False, 0.0, -0.0, 0j, 1, True, 1.0, 1+0j)
    mixed = (numeric + ("A", b"A", None)) * 21
    opaque = (Opaque(), Opaque(), Unhashable(), Number(1), Text("A"), Binary(b"A"))
    ineligible = opaque + (True, 0.0, None, (3,), frozenset(), float("nan"))
    sentinels = (False, 0, None, True, (), "", b"", Ellipsis, NotImplemented, Opaque(), Unhashable())
    fault = same + (-100, -101)
    late = (1, 2) * 2049 + (-100, -101)
    return {
        "empty": ((),),
        "singleton": ((7,),),
        "short": ((2, 4, 2, 1, 3, 4), (0, 0, 0, 1, 1, 0)),
        "repeated": (same, tuple(x % 3 for x in same)),
        "projection": (seq[:8192], tuple(i // 32 for i in seq[:8192])),
        "distinct": (seq[:4101],),
        "late-input": (shift,),
        "late-projection": (seq[:len(shift)], shift),
        "alternating": (seq[:len(alternate)], alternate),
        "rollover": ((0,) * 80 + seq + (0, 1, 2, 8192) * 32,),
        "colliding-input": (collisions,),
        "colliding-projection": (seq[:len(collisions)], collisions),
        "unicode": (texts,),
        "bytes-text": (("same", b"same", "", b"", "tail", b"tail") * 41,),
        "numeric": (numeric * 31,),
        "mixed-projection": (seq[:len(mixed)], mixed),
        "ineligible-input": (ineligible * 24, (0, 1) * (12 * len(ineligible))),
        "ineligible-projection": (seq[:len(ineligible)*24], ineligible * 24),
        "late-mixed": ((1,) * 4112 + opaque + (True, 1, 1.0, 1),),
        "int-subclass": ((Number(1), Number(2)) * 40,),
        "str-subclass": ((Text("x"), Text("y")) * 40,),
        "bytes-subclass": ((Binary(b"x"), Binary(b"y")) * 40,),
        "unhashable": ((Unhashable(), Unhashable()) * 51,),
        "opaque-projection": ((0, 1, 2) * 80, opaque[:3] * 80),
        "answers": (seq[:len(sentinels)] * 30, None, sentinels),
        "prepare-key": (fault, None, None, ("prepare", len(same), KeyError())),
        "finish-key": (seq[:len(fault)], fault, None, ("finish", len(same), KeyError())),
        "prepare-error": (seq[:71], None, None, ("prepare", 45, ValueError())),
        "finish-error": (seq[:71], None, None, ("finish", 45, ArithmeticError())),
        "stop-prepare": ((1,), None, None, ("prepare", 0, StopIteration())),
        "stop-finish": ((4, 3, 2), None, None, ("finish", 1, StopIteration())),
        "late-stop-prepare": (late, None, None, ("prepare", len(late)-2, Halt())),
        "late-stop-finish": (seq[:len(late)], late, None, ("finish", len(late)-2, Halt())),
        "recovery": (same, tuple(x % 3 for x in same), ("fresh", b"second", None)),
    }


def _trial(run, items, mids=None, answers=None, failure=None):
    """Compile an ordered callback trace with optional positions for legitimate reuse."""
    inputs, middle = {}, {}
    schedule, expected = [], []
    stop, error = None, None
    if failure:
        stage, index, error = failure
    for i, (raw, value) in enumerate(zip(items, items if mids is None else mids, strict=True)):
        key = _key(raw)
        repeated = key[0] != 3 and key in inputs
        # Positive codes denote prepare calls. Negative codes denote finish calls.
        code, mid = inputs.setdefault(key, (len(inputs)+1, value))
        schedule.append((code, repeated))
        if failure and i == index and stage == "prepare":
            stop = code
            break
        key = _key(mid)
        optional = repeated or (key[0] != 3 and key in middle)
        if key not in middle:
            answer = len(middle)+1 if answers is None else answers[len(middle)]
            middle[key] = -(len(middle)+1), answer
        code, answer = middle[key]
        schedule.append((code, optional))
        expected.append(answer)
        if failure and i == index and stage == "finish":
            stop = code
            break

    calls = []
    fired, issue = False, None

    def observe(table, item):
        nonlocal fired, issue
        if fired:
            issue = "continued"
            raise AssertionError
        entry = table.get(_key(item))
        if entry is None:
            issue = "foreign"
            raise AssertionError
        code, value = entry
        calls.append(code)
        if code == stop:
            fired = True
            raise error
        return value

    def prepare(x):
        return observe(inputs, x)

    def finish(x):
        return observe(middle, x)

    caught = None
    try:
        result = run(prepare, finish, items)
    except (Exception, SystemExit) as exc:
        caught = exc
    if issue:
        return issue
    if failure:
        valid = isinstance(caught, RuntimeError) if isinstance(error, StopIteration) else caught is error
        if not fired or not valid:
            return "error"
    elif caught is not None:
        return "raised"

    # The examples keep every mandatory occurrence of a code before its optional
    # occurrences. Greedily matching duplicates therefore cannot hide a required call.
    cursor = 0
    for code, optional in schedule:
        if cursor < len(calls) and calls[cursor] == code:
            cursor += 1
        elif not optional:
            return "order"
    if cursor != len(calls):
        return "extra"
    if failure:
        return None
    if type(result) is not tuple:
        return "container"
    if len(result) != len(expected):
        return "length"
    for got, wanted in zip(result, expected):
        if type(got) is not type(wanted):
            return "type"
        if got is not wanted and _key(got) != _key(wanted):
            return "value"
    return None


def probe(run):
    """Return every case, with None on pass or a stable failure category."""
    touched = []
    tests = _examples(touched)
    if tuple(tests) != CASES:
        raise AssertionError("inconsistent case names")
    results = {}
    for name, args in tests.items():
        touched.clear()
        outcome = _trial(run, *args)
        results[name] = "touched" if touched else outcome
    return results
