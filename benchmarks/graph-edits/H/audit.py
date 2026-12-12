"""Reference evaluation of complete replies after input replacements."""


def _value(x, where, bounded):
    kind = type(x)
    if x is None:
        return
    if kind is int:
        if not -(1 << 63) <= x < (1 << 63):
            raise ValueError(f"{where} is outside signed 64-bit range")
        return
    if kind is not str and kind is not bytes:
        raise TypeError(f"{where} must be a plain int, str, bytes or None")
    if bounded:
        size = len(x)
        if kind is str and size < 4096:
            size = len(x.encode("utf-8", "surrogatepass"))
        if size >= 4096:
            raise ValueError(f"{where} must occupy less than 4 KiB")


def _index(i, stop, where):
    if type(i) is not int:
        raise TypeError(f"{where} needs a plain integer index")
    if not 0 <= i < stop:
        raise ValueError(f"{where} is outside [0, {stop})")


def _sizes(inputs, nodes, targets, frames):
    limits = (
        ("inputs", inputs, 10, 600),
        ("nodes", nodes, 200, 3000),
        ("targets", targets, 1, 160),
        ("frames", frames, 36, 160),
        ("node evaluations", nodes * frames, 20000, 120000),
    )
    for name, count, low, high in limits:
        if not low <= count <= high:
            raise ValueError(f"expected {low} to {high} {name}, got {count}")


def _replay(case, bounded):
    if type(case) is not tuple:
        raise TypeError("case must be a plain tuple")
    if len(case) != 4:
        raise ValueError("expected (initial, nodes, targets, frames)")
    initial, nodes, targets, frames = case
    if type(initial) is not tuple or type(nodes) is not tuple or type(targets) is not tuple:
        raise TypeError("initial, nodes and targets must be plain tuples")
    if type(frames) is not list:
        raise TypeError("frames must be a plain list")
    if not frames:
        raise ValueError("missing initial frame")
    m = len(initial)
    if bounded:
        _sizes(m, len(nodes), len(targets), len(frames))

    for i, value in enumerate(initial):
        _value(value, f"initial[{i}]", bounded)
    for j, node in enumerate(nodes):
        if type(node) is not tuple:
            raise TypeError(f"nodes[{j}] must be a plain tuple")
        if len(node) != 2:
            raise ValueError(f"nodes[{j}] needs a callable and parents")
        fn, parents = node
        if not callable(fn) or type(parents) is not tuple:
            raise TypeError(f"nodes[{j}] needs a callable and a plain tuple of parents")
        for p, index in enumerate(parents):
            _index(index, m + j, f"nodes[{j}] parent {p}")
    for i, index in enumerate(targets):
        _index(index, m + len(nodes), f"targets[{i}]")

    inputs = list(initial)
    replies = []
    for t, edits in enumerate(frames):
        if type(edits) is not dict:
            raise TypeError(f"frames[{t}] must be a plain dict")
        if t == 0 and edits:
            raise ValueError("frames[0] must be empty")
        for index, value in edits.items():
            _index(index, m, f"frames[{t}] input")
            _value(value, f"frames[{t}][{index}]", bounded)
            inputs[index] = value

        # Start afresh so no node can see a previous frame's computed value.
        values = inputs.copy()
        for index, (fn, parents) in enumerate(nodes, m):
            args = tuple(values[p] for p in parents)
            try:
                value = fn(*args)
            except Exception as exc:
                raise ValueError(f"frame {t} node {index} callback failed") from exc
            _value(value, f"frame {t} node {index} result", bounded)
            values.append(value)
        replies.append(tuple(values[i] for i in targets))
    return replies


def validate(case) -> list[tuple]:
    """Check one graph case and recompute every node exactly once per frame."""
    return _replay(case, False)


def validate_workload(case) -> list[tuple]:
    """Also enforce the workload counts and per-value payload limit."""
    return _replay(case, True)
