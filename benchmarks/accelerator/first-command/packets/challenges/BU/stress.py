"""All-or-nothing batches with one noninteger near the end of the input."""

import json


def _compact(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def _entry(kind, value):
    if kind == "sum":
        source = "sum((lot[1] - lot[2]) * fee[3] for lot in lots for fee in fees if fee[0] == lot[0])"
        data = {
            "lots": [[1, 12, 3, 0], [2, 4, 7, 0], [1, 12, 3, 0], [3, 1000000, 0, 0]],
            "fees": [[1, 0, 0, 8], [4, 0, 0, -1000000], [2, 0, 0, -2], [1, 0, 0, value]],
        }
        # Two equal lots each leave nine units. Code two leaves minus three.
        answer = 18 * (8 + value) + 6
    elif kind == "ranges":
        source = "sum(i - j + 1 for i in range(n) for j in range(i + 1))"
        data = {"n": value}
        # Each row contributes a triangular number.
        answer = value * (value + 1) * (value + 2) // 6
    elif kind == "step":
        source = ""
        data = [[4, -3], [[[0, 1, 2], [1, 0, 1]]], value]
        # The swap adds three to both coordinates every two ticks.
        shift = 3 * (value // 2)
        answer = [shift - 1, shift + 5] if value % 2 else [shift + 4, shift - 3]
    else:
        source = ""
        # A lap costs one. Two more steps from station two cost eight.
        laps = 3 * value
        queries = [[0, laps], [2, laps + 2], [1, 0], [0, laps], [2, 0]]
        data = [[1, 2, 0], [5, -7, 3], queries]
        answer = [[0, value], [1, value + 8], [1, 0], [0, value], [2, 0]]
    return [kind, source, data], answer


def cases():
    """Build four complete controls and their final-line mutations."""
    kinds = ("sum", "ranges", "step", "walk")
    plans = (
        ("fees", "fraction", 128, b"\n", True, 6),
        ("slots", "quoted", 11, b"\r\n", False, 5),
        ("passes", "boolean", 18, b"\n", False, 5),
        ("routes", "nulltick", 31, b"\r\n", True, 7),
    )
    result = []
    for offset, (good, bad, count, ending, terminated, value) in enumerate(plans):
        earlier = [_entry(kinds[(i + offset) % 4], i // 4) for i in range(count - 1)]
        prefix = b"".join(_compact(job) + ending for job, _ in earlier)
        answers = b"".join(_compact(answer) + b"\n" for _, answer in earlier)
        kind = kinds[offset]
        final, answer = _entry(kind, value)
        suffix = ending if terminated else b""
        raw = prefix + _compact(final) + suffix
        result.append((good, raw, answers + _compact(answer) + b"\n"))

        # The serialized control is already immutable. Change a single
        # leaf of the last request without changing its surrounding shape.
        data = final[2]
        if kind == "sum":
            data["fees"][-1][-1] = 6.5
        elif kind == "ranges":
            data["n"] = "5"
        elif kind == "step":
            data[1][-1][-1][-1] = True
        else:
            data[2][-1][-1] = None
        result.append((bad, prefix + _compact(final) + suffix, None))
    return tuple(result)
