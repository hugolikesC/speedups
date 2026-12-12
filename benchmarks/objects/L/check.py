"""Check the raw UTF-8 export, display order and subtitle editing history."""

from hashlib import sha256
import json
from unicodedata import normalize

from records import cases


_HEADER = ('Titre "guide"', "Dossier\\piste", "Position (ms)", "Sélection", "Lecture",
           'Chercher\t"Café"', 'Chercher\t"Cafe\u0301"')
_COLUMNS = ("In (ms)", "Out (ms)", 'English "voice"', "Français",
            "日本語\n字幕", "العَرَبِيَّة", "Vérifié")


def _wire(record):
    return json.dumps(record, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def _typed(pairs):
    # Plain Python equality would treat True and 1 as interchangeable.
    return [(key, type(value), value) for key, value in pairs]


def _check_record(record):
    assert type(record) is dict and 1 <= len(record) <= 400
    for key, value in record.items():
        assert type(key) is str and len(key) <= 4096
        if type(value) is int:
            assert -(1 << 63) <= value < 1 << 63
        elif type(value) is str:
            assert len(value) <= 4096
        else:
            assert type(value) is bool or value is None
    wire = _wire(record)  # Strict UTF-8 rejects surrogate code points.
    assert wire[:1] == b"{" and wire[-1:] == b"}" and min(wire) >= 32
    decoded = json.loads(wire, object_pairs_hook=list)
    assert _typed(decoded) == _typed(record.items())
    return wire


def _review(group, start):
    timeline, tracks, blank, paste, notes, adjusted, approved, hidden, playing = group
    assert timeline == tracks and _wire(timeline) != _wire(tracks)
    assert _typed(timeline.items()) == _typed((k, tracks[k]) for k in timeline)
    selected = timeline["Sélection"]
    assert type(selected) is int and start < selected <= start + 4
    prefix = f"{selected:03d}\t"
    keys = list(timeline)
    columns = _COLUMNS
    numbers = range(start + 1, min(48, start + 8) + 1)
    for step, record in enumerate(group):
        suffixes = columns + (("Notes\\repères",) if 4 <= step <= 6 else ())
        if 1 <= step <= 6:
            order = [f"{i:03d}\t{col}" for col in suffixes for i in numbers]
        else:
            order = [f"{i:03d}\t{col}" for i in numbers for col in suffixes]
        assert tuple(record) == _HEADER + tuple(order)
        previous_end = -1
        texts = []
        for i in numbers:
            cue = f"{i:03d}\t"
            a, b = (record[cue + name] for name in columns[:2])
            assert type(a) is type(b) is int and previous_end < a < b
            previous_end = b
            texts.extend(record[cue + name] for name in columns[2:6])
            assert type(record[cue + "Vérifié"]) is bool
        assert all(type(text) is str for text in texts)
        for term in ("Café", "Cafe\u0301"):
            assert record[f'Chercher\t"{term}"'] == sum(text.count(term) for text in texts)
        assert record["Lecture"] is (step == 8)
        if step == 8:
            assert record["Sélection"] is None
        else:
            assert type(record["Sélection"]) is int and record["Sélection"] == selected
        assert record["Position (ms)"] == record[prefix + columns[int(step == 8)]]

    cell, = (k for k in keys[7:] if tracks[k] != blank[k])
    assert cell.startswith(prefix) and blank[cell] == ""
    lines = tracks[cell].splitlines()
    assert len(lines) == 2 and paste[cell] == " ".join(lines)
    assert abs(adjusted[prefix + "Out (ms)"] - notes[prefix + "Out (ms)"]) in (80, 120)
    assert paste[cell] in adjusted[prefix + "Notes\\repères"]
    assert adjusted[prefix + "Vérifié"] is False and approved[prefix + "Vérifié"] is True
    assert all(approved[k] == hidden[k] == playing[k] for k in keys[7:])


def check(seed):
    sample = cases(seed)
    assert type(sample) is dict and list(sample) == ["walking-tour-subtitles"]
    frames = sample["walking-tour-subtitles"]
    assert type(frames) is list and len(frames) == 108
    assert len({id(row) for row in frames}) == len(frames)
    size = sum(map(len, frames))
    assert 1500 <= size <= 40000
    wires = [_check_record(row) for row in frames]
    total = sum(map(len, wires))
    assert total < 4 * 1024**2
    for start in range(12):
        offset = 9 * start
        _review(frames[offset:offset + 9], 4 * start)
        if offset:
            previous, current = frames[offset - 1], frames[offset]
            shared = (previous.keys() & current.keys()).difference(_HEADER)
            assert len(shared) == 28 and all(previous[k] == current[k] for k in shared)

    whole = b"".join(wires)
    for token in (b'\\"', b"\\\\", b"\\n", b"\\r\\n", b"\\t", b"\\f", b"\\u001f"):
        assert token in whole
    for token in ("Café", "Cafe\u0301", "日本語", "العَرَبِيَّة", "🧑🏽‍🎨", "\u2028", "\u2068"):
        assert token.encode("utf-8") in whole
    assert _HEADER[-1] != _HEADER[-2] and normalize("NFC", _HEADER[-1]) == _HEADER[-2]
    for stop, name in enumerate(("Café des Nuages", "Cafe\u0301 du Jardin")):
        assert name in frames[0][f"{4 * stop + 1:03d}\t{_COLUMNS[2]}"]
        assert frames[0][_HEADER[5 + stop]] == 8
    assert list(map(_wire, cases(seed)["walking-tour-subtitles"])) == wires
    assert list(map(_wire, frames)) == wires
    digest = sha256()
    for wire in wires:
        digest.update(len(wire).to_bytes(4, "big"))
        digest.update(wire)
    print(seed, len(frames), "frames,", size, "fields,", total, "bytes,", digest.hexdigest())


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions to run these checks")
    for seed in (1, 2):
        check(seed)
