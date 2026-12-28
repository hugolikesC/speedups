"""Compare against a reviewed trial module supplied as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
import sys

from workloads import cases, label, special


def load_trial(path):
    spec = spec_from_file_location("column_trial", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def literal(payload):
    """Follow each individual reference forward through every swap."""
    _, source, program, edits = payload
    current = list(program)

    def render():
        out = bytearray()
        for column in source:
            for a, b in current:
                if column == a:
                    column = b
                elif column == b:
                    column = a
            out.append(column)
        return bytes(out)

    frames = [render()]
    for slot, pair in edits:
        current[slot] = pair
        frames.append(render())
    return tuple(frames)


def boundaries():
    yield "keys", b"abac", (), ()
    # Two exchanges on the same column do not commute.
    yield ("keys", bytes((0, 1, 0, 2)), (bytes((0, 1)), bytes((1, 2))),
           ((0, bytes((0, 2))),))
    yield "keys", b"", (b"ab",), ((0, b"ac"),)
    yield "keys", b"babaa", (b"ab",), ((0, b"ba"), (0, b"ba"), (0, b"ac"))
    # Interleaved sections, duplicate references, a changed section and a
    # cross-section swap. Subsequent changes must use the updated program.
    yield ("keys", b"ajikaac", (b"ab", b"ij", b"bc", b"jk", b"ac"),
           ((2, b"cd"), (1, b"ik"), (4, b"ij"), (0, b"ak"), (1, b"ij")))
    yield ("keys", b"abij", (b"ab", b"ij", b"bc"),
           ((0, b"ai"), (0, b"ab"), (2, b"ac")))
    yield ("keys", bytes((0, 255, 7, 8, 0)), (b"\x00\xff", b"\x07\x08"),
           ((1, b"\x00\x07"), (0, b"\xfe\xff"), (1, b"\x00\xff")))
    # Both sides of the short-input boundary, plus an exchange of equal codes.
    for n in (256, 257):
        yield ("keys", (bytes(range(256)) + b"\xff")[:n], (b"bc", b"ce"),
               ((0, b"bb"), (1, b"cb")))
    # More distinct commands than a small rule cache can hold.
    unique = tuple(bytes((i, i + 1)) for i in range(66))
    yield "keys", bytes((0, 1, 66)), unique, ((65, unique[0]), (0, unique[1]))
    # Distant replacements with a non-power-of-two script.
    script = (b"ab", b"cd", b"bc", b"de") * 6 + (b"ac",)
    yield ("keys", b"cedabbe", script,
           ((1, b"ae"), (24, b"ed"), (0, b"bd"), (11, b"bc")))


def validate(payload):
    assert type(payload) is tuple and len(payload) == 4
    kind, source, commands, edits = payload
    assert type(kind) is str and kind == "keys" and type(source) is bytes
    assert type(commands) is tuple and type(edits) is tuple
    assert all(type(pair) is bytes and len(pair) == 2 for pair in commands)
    for edit in edits:
        assert type(edit) is tuple and len(edit) == 2
        slot, pair = edit
        assert type(slot) is int and 0 <= slot < len(commands)
        assert type(pair) is bytes and len(pair) == 2
    assert len(repr(payload).encode("ascii")) <= 1 << 20


def verify_origins(payload, frames):
    """Move the field identities forward, then decode each finished preview."""
    _, source, script, edits = payload
    current = list(script)
    for step, frame in enumerate(frames):
        if step:
            index, change = edits[step - 1]
            current[index] = change
        occupants = bytearray(range(256))
        for a, b in current:
            occupants[a], occupants[b] = occupants[b], occupants[a]
        assert frame.translate(occupants) == source, ("wrong field identity", step)


def verify(trial, payload, edge=False):
    validate(payload)
    _, source, _, edits = payload
    reference = trial.direct(payload)
    if edge:
        assert literal(payload) == reference, ("literal mismatch", payload)
    assert len(repr(reference).encode("ascii")) <= 1 << 20
    results = (reference, trial.strong(payload), trial.optimized(payload), special(payload))
    for name, answer in zip(("direct", "strong", "optimized", "special"), results):
        assert type(answer) is tuple and len(answer) == len(edits) + 1, name
        for step, (frame, expected) in enumerate(zip(answer, reference)):
            assert type(frame) is bytes and len(frame) == len(source), (name, step)
            assert frame == expected, (name, step, "different snapshot")
    verify_origins(payload, reference)
    split = len(edits) // 2
    assert special(payload[:3] + (edits[:split],)) == reference[:split + 1]
    return results


def main(path):
    if not __debug__:
        raise RuntimeError("enable assertions for these checks")
    trial = load_trial(path)
    titles = label()
    assert type(titles) is tuple and len(titles) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in titles)
    saved = []
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        if previous is not None:
            assert all(previous[k] != jobs[k] for k in jobs)
        previous = jobs
        for payload in jobs.values():
            saved.append(verify(trial, payload))
    for payload in boundaries():
        saved.append(verify(trial, payload, edge=True))
    for expected, *others in saved:
        assert all(result == expected for result in others)
    print("OK", len(saved), "payloads and", sum(len(r[0]) for r in saved),
          "ordered snapshots per method, including exact types and saved results")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -B check.py path/to/trial.py")
    main(sys.argv[1])
