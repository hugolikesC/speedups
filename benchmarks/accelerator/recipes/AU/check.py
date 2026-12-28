"""Check complete garden planning replies across four accelerator settings."""

import re

import example
from speedups.accelerator import Accelerator


def _hand():
    setup = ((("labels", b" A\t B \n\nC"),),
             (("long", 48), ("long_extra", 12), ("short", 30), ("short_extra", 6),
              ("loaded", 42), ("spare", 60)))
    plans = (("labels", "long"), ("labels", "short"), ("labels", "long"))
    frames = (
        ((), (), plans),
        ((("labels", 6, 8, b""),), (), plans),
        ((("labels", 2, 3, b""),), (("loaded", 40), ("spare", 41)), plans),
        ((("labels", 2, 3, b""),), (), plans),
        ((("labels", 3, 4, b"\n"),), (("short_extra", 12),), plans),
        ((("labels", 5, 5, b" \t"),), (("spare", 42),), plans),
        ((("labels", 0, 7, b"\t\n "),), (), plans),
        ((("labels", 0, 0, b"A\n"),), (), plans),
    )
    # First two captions take 30 and 18 mm. Joining them keeps one gap
    # and removes two edge cells. Removing the last gap between A and B
    # removes another cell. A fresh line before C restores one net cell.
    pairs = (
        ((48, 0, "spare"), (48, 18, "rail short")),
        ((42, 0, "loaded"), (42, 12, "rail short")),
        ((42, 0, "roll short"), (42, 12, "rail short")),
        ((36, 0, "loaded"), (36, 6, "loaded")),
        ((42, 0, "roll short"), (42, 12, "roll short")),
        ((42, 0, "spare"), (42, 12, "spare")),
        ((0, 0, "empty"), (0, 0, "empty")),
        ((18, 0, "loaded"), (18, 0, "loaded")),
    )
    return (setup, frames), tuple((a, b, a) for a, b in pairs)


def _plain(value):
    if type(value) is tuple:
        for part in value:
            _plain(part)
    else:
        assert type(value) in (bytes, str, int, bool, type(None))


def _length(sheet):
    assert type(sheet) is bytes
    assert all(c in (9, 10) or 32 <= c <= 126 for c in sheet)
    words = (row.split() for row in sheet.split(b"\n"))
    return 6 * sum(sum(map(len, row)) + len(row) + 1 for row in words if row)


def _check_plan(payload, answer):
    (files, supplies), frames = payload
    assert type(frames) is tuple and 8 <= len(frames) <= 32
    sheets = dict(files)
    lengths = {name: _length(sheet) for name, sheet in files}
    resources = dict(supplies)
    assert len(sheets) == len(files) and len(resources) == len(supplies)
    assert sheets.keys().isdisjoint(resources)
    assert len(answer) == len(frames)
    for (edits, changes, plans), row in zip(frames, answer):
        for name, a, b, patch in edits:
            current = sheets[name]
            assert 0 <= a <= b <= len(current) and type(patch) is bytes
            sheets[name] = current[:a] + patch + current[b:]
            lengths[name] = _length(sheets[name])
        assert dict(changes).keys() <= resources.keys()
        resources.update(changes)
        assert len(row) == len(plans)
        for (name, rail), (length, extra, status) in zip(plans, row):
            assert type(length) is type(extra) is int and type(status) is str
            assert length == lengths[name]
            assert extra == max(0, length - resources[rail])
            roll = next((r for r in ("loaded", "spare") if resources[r] >= length), "roll short")
            if length > resources[rail] + resources[rail + "_extra"]:
                roll = "rail short"
            assert status == (roll if length else "empty")


def _check(payload, expected=None):
    _plain(payload)
    before = repr(payload).encode("ascii")
    assert len(before) < 2 ** 21
    reference = example.direct(payload)
    _plain(reference)
    _check_plan(payload, reference)
    if expected is not None:
        assert reference == expected
    saved = []
    for engine in (Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True), Accelerator()):
        result = example.integrated(engine, payload)
        _plain(result)
        assert result == reference
        # Equal values alone would allow booleans to stand in for integers.
        assert repr(result) == repr(reference)
        saved.append(result)
    assert all(reply == reference for reply in saved)
    assert repr(payload).encode("ascii") == before
    size = len(repr(reference).encode("ascii"))
    assert size < 2 ** 20
    return len(payload[1]), sum(map(len, reference)), len(before), size


def main():
    label = example.label()
    assert type(label) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,70}", label)
    print("case, frames, plans, input bytes, reply bytes")
    print("hand", *_check(*_hand()))
    previous = {}
    for seed in (1, 2):
        data = example.inputs(seed)
        assert type(data) is dict and tuple(data) == ("local", "turnover")
        assert data == example.inputs(seed)
        for key, payload in data.items():
            assert previous.get(key) != payload
            print(seed, key, *_check(payload))
        previous = data
    print("PASS")


if __name__ == "__main__":
    main()
