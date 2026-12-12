"""Independent full graph replay and byte-for-byte checks of a direct implementation."""

import json


def _value(x, where):
    if x is None or type(x) is str:
        return
    if type(x) is not int:
        raise TypeError(f"{where} must be an exact int, str or None")
    if not -(10**18) <= x <= 10**18:
        raise ValueError(f"{where} is outside the permitted integer range")


def _index(i, stop, where):
    if type(i) is not int:
        raise TypeError(f"{where} needs a plain integer index")
    if not 0 <= i < stop:
        raise ValueError(f"{where} is outside [0, {stop})")


def _check_graph(case):
    if type(case) is not tuple:
        raise TypeError("case must be a plain tuple")
    if len(case) != 5:
        raise ValueError("expected (initial, nodes, targets, names, frames)")
    initial, nodes, targets, names, frames = case
    if any(type(field) is not tuple for field in (initial, nodes, targets, names)):
        raise TypeError("initial, nodes, targets and names must be plain tuples")
    if type(frames) is not list:
        raise TypeError("frames must be a plain list")

    m, n, t, f = len(initial), len(nodes), len(targets), len(frames)
    for label, count, low, high in (
        ("inputs", m, 30, 1200),
        ("nodes", n, 150, 2600),
        ("outputs", t, 32, 180),
        ("frames", f, 70, 160),
        ("node evaluations", n * f, 20_000, 160_000),
    ):
        if not low <= count <= high:
            raise ValueError(f"expected {low} to {high} {label}, got {count}")
    if len(names) != t:
        raise ValueError("each target needs one name")
    if any(type(name) is not str for name in names):
        raise TypeError("names must contain only plain strings")
    if len(set(names)) != t:
        raise ValueError("names must be distinct")

    for i, value in enumerate(initial):
        _value(value, f"initial[{i}]")
    for j, entry in enumerate(nodes):
        if type(entry) is not tuple:
            raise TypeError(f"nodes[{j}] must be a plain tuple")
        if len(entry) != 2:
            raise ValueError(f"nodes[{j}] must be a pair")
        fn, parents = entry
        if not callable(fn) or type(parents) is not tuple:
            raise TypeError(f"nodes[{j}] needs a callable and a plain tuple of parents")
        for k, p in enumerate(parents):
            _index(p, m + j, f"nodes[{j}] parent {k}")
    for k, target in enumerate(targets):
        _index(target, m + n, f"targets[{k}]")


def validate(case) -> list[bytes]:
    """Validate the case and compute every complete JSON reply from scratch."""
    _check_graph(case)
    initial, nodes, targets, names, frames = case
    inputs = list(initial)
    replies = []
    for t, edits in enumerate(frames):
        if type(edits) is not dict:
            raise TypeError(f"frames[{t}] must be a plain dict")
        if t == 0 and edits:
            raise ValueError("the first frame must be empty")
        for i, x in edits.items():
            _index(i, len(inputs), f"frames[{t}] input")
            _value(x, f"frames[{t}][{i}]")
            inputs[i] = x

        values = inputs.copy()
        for slot, (fn, parents) in enumerate(nodes, len(inputs)):
            args = tuple(values[p] for p in parents)
            try:
                result = fn(*args)
            except Exception as exc:
                raise ValueError(f"frame {t} node {slot} failed") from exc
            _value(result, f"frame {t} node {slot} result")
            values.append(result)

        rows = sorted(zip(names, (values[i] for i in targets)))
        text = json.dumps(rows, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
        replies.append((text + "\n").encode("ascii"))
    return replies


def _unchanged(history):
    # All valid keys and values are immutable. Identity also catches 1 -> True
    # and replacement by an equal but distinct object, without calling equality.
    for t, (edits, before) in enumerate(history):
        if len(edits) != len(before) or any(
            k is not old_k or v is not old_v
            for (k, v), (old_k, old_v) in zip(edits.items(), before)
        ):
            raise AssertionError(f"direct modified the edits for frame {t}")


def exercise(case, direct) -> list[bytes]:
    """Check one fresh direct instance against full replay and return its replies."""
    if not callable(direct):
        raise TypeError("direct must be a factory")
    expected = validate(case)
    initial, _, _, names, frames = case
    originals = [(frame, tuple(frame.items())) for frame in frames]
    runner = direct(initial, names)
    exposed = []
    actual = []
    for t, ((_, items), wanted) in enumerate(zip(originals, expected, strict=True)):
        # Give the implementation a normal dict, isolated from the supplied case.
        edits = dict(items)
        exposed.append((edits, items))
        try:
            got = runner.apply(edits)
        except Exception as exc:
            raise AssertionError(f"direct failed on frame {t}") from exc
        finally:
            _unchanged(exposed)
        if type(got) is not bytes:
            raise AssertionError(f"direct frame {t} must return plain bytes")
        if got != wanted:
            offset = next(
                (i for i, (a, b) in enumerate(zip(got, wanted)) if a != b),
                min(len(got), len(wanted)),
            )
            raise AssertionError(f"direct frame {t} differs at byte {offset}")
        actual.append(got)

    del runner
    _unchanged(exposed)
    if len(frames) != len(originals) or any(
        frame is not original for frame, (original, _) in zip(frames, originals)
    ):
        raise AssertionError("direct changed the frame list")
    _unchanged(originals)
    return actual
