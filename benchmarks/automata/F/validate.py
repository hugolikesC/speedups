"""Independent full replay of byte-indexed finite-state scanners."""

_MAX_REVISION = 256 * 1024


def _tables(transitions, costs):
    if type(transitions) is not tuple or type(costs) is not tuple:
        raise TypeError("both tables must be plain tuples")
    n = len(transitions)
    if not 1 <= n <= 16 or len(costs) != n:
        raise ValueError("tables must have the same number of rows from 1 to 16")
    for name, table, low, high in (
        ("transitions", transitions, 0, n - 1),
        ("costs", costs, -(1 << 31), (1 << 31) - 1),
    ):
        for s, row in enumerate(table):
            if type(row) is not tuple:
                raise TypeError(f"{name}[{s}] must be a plain tuple")
            if len(row) != 256:
                raise ValueError(f"{name}[{s}] must have 256 entries")
            for b, value in enumerate(row):
                if type(value) is not int:
                    raise TypeError(f"{name}[{s}][{b}] must be a plain integer")
                if not low <= value <= high:
                    raise ValueError(f"{name}[{s}][{b}] outside allowed range")


def _walk(data, transitions, costs, state):
    score = 0
    for byte in data:
        score += costs[state][byte]
        state = transitions[state][byte]
    return state, score


def reference(data, transitions, costs, state=0) -> tuple[int, int]:
    """Scan one byte string from any valid state with a fresh zero score."""
    if type(data) is not bytes or type(state) is not int:
        raise TypeError("expected plain bytes and a plain integer start state")
    if len(data) > 2**32:
        raise ValueError("document exceeds 2**32 bytes")
    _tables(transitions, costs)
    if not 0 <= state < len(transitions):
        raise ValueError("start state outside table")
    return _walk(data, transitions, costs, state)


def _stream(initial, edits):
    if type(initial) is not bytes or type(edits) is not list:
        raise TypeError("expected plain initial bytes and a plain list of edits")
    if not 56 <= len(edits) <= 104:
        raise ValueError("expected 56 to 104 edits")
    length = total = len(initial)
    if length > _MAX_REVISION:
        raise ValueError("initial document exceeds 256 KiB")

    inserted = deleted = replaced = False
    for i, edit in enumerate(edits):
        if type(edit) is not tuple:
            raise TypeError(f"edit {i} must be a plain tuple")
        if len(edit) != 3:
            raise ValueError(f"edit {i} must contain start, stop and data")
        start, stop, data = edit
        if type(start) is not int or type(stop) is not int or type(data) is not bytes:
            raise TypeError(f"edit {i} requires plain integer offsets and plain bytes")
        if not 0 <= start <= stop <= length:
            raise ValueError(f"edit {i} outside the current document")
        removed = stop - start
        length += len(data) - removed
        if len(data) > _MAX_REVISION or length > _MAX_REVISION:
            raise ValueError(f"edit {i} exceeds 256 KiB")
        total += length
        if removed and data:
            replaced = True
        elif removed:
            deleted = True
        elif data:
            inserted = True

    if not 2_000_000 <= total <= 12_000_000:
        raise ValueError("summed document lengths must be 2000000 to 12000000 bytes")
    if not (inserted and deleted and replaced):
        raise ValueError("need a nonempty insertion, deletion and replacement")


def validate(sample) -> list[tuple[int, int]]:
    """Check a generated sample and return the initial and all revised answers."""
    if type(sample) is not tuple:
        raise TypeError("sample must be a plain tuple")
    if len(sample) != 4:
        raise ValueError("expected initial, transitions, costs and edits")
    doc, transitions, costs, edits = sample
    _tables(transitions, costs)
    _stream(doc, edits)

    answers = [_walk(doc, transitions, costs, 0)]
    for start, stop, data in edits:
        doc = doc[:start] + data + doc[stop:]
        answers.append(_walk(doc, transitions, costs, 0))
    return answers
