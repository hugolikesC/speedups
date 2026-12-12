"""Independent four-frame regression for an obsolete saved dashboard answer."""
import measure


def audit(run):
    rows = list(map(str, range(24)))
    # A panel, one silent edit, a detail view, then an edit of unrelated tiles.
    frames = [({}, rows.copy()), ({"0": 5}, []), ({}, ["0"]),
              (dict.fromkeys(rows[3:], 1), rows.copy())]
    expected = [[None] * 24, [], [5], [5, None, None] + [1] * 21]
    output = list(run(lambda q, read: read(q), {}, iter(frames)))
    if len(output) != len(expected):
        raise AssertionError("wrong frame count")
    for i, (got, want) in enumerate(zip(output, expected), 1):
        if type(got) is not list or len(got) != len(want):
            raise AssertionError(f"bad output shape at frame {i}")
        for j, (a, b) in enumerate(zip(got, want), 1):
            if type(a) is not type(b) or a != b:
                raise AssertionError(f"frame {i} item {j} expected {b!r}, got {a!r}")
    return {"ok": True, "frames": len(output), "requests": sum(map(len, expected))}


if __name__ == "__main__":
    failures = {}
    for name, method in measure.methods().items():
        try:
            audit(method)
        except AssertionError as error:
            failures[name] = str(error)
    if failures != {"E": "frame 4 item 1 expected 5, got None"}:
        raise AssertionError(f"Unexpected regression result {failures}")
    print("Reproduced the original defect in E. All seven other methods passed.")
