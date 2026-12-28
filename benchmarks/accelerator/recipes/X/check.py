"""Check source locations and drill order, including tied and repeated changes."""

from string import ascii_letters, digits

import example
from speedups.accelerator import Accelerator


def verify_shape(payload, reply):
    assert type(reply) is tuple and len(reply) == len(payload)
    assert len(repr(reply).encode("utf-8")) < 2**20
    for sheets, page in zip(payload, reply):
        assert type(page) is tuple and len(page) == 4
        for entry in page:
            assert type(entry) is tuple and len(entry) == 3
            sheet, span, code = entry
            assert type(sheet) is int and 0 <= sheet < len(sheets)
            assert type(span) is tuple and len(span) == 2
            start, end = span
            assert type(start) is int and type(end) is int
            assert 0 <= start < end <= len(sheets[sheet])
            assert type(code) is str
            assert sheets[sheet][start:end].startswith("Change " + code + " ")


def compare(payload, expected):
    before = repr(payload)
    baseline = example.direct(payload)
    verify_shape(payload, baseline)
    assert baseline == expected
    held = []
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        actual = example.integrated(engine, payload)
        verify_shape(payload, actual)
        assert actual == expected
        held.append(actual)
    assert repr(payload) == before
    assert baseline == expected and all(result == expected for result in held)


def hand_check():
    first = ("Cue\n"
             "Change A01 target 30s runs 37/42/25s\n"
             "Change A02 target 40s runs 39/41/38s\n"
             "Change A03 target 20s runs 31/34/33s")
    other = ("Change B01 target 50s runs 59/60/53s\n"
             "Change B02 target 45s runs 60/51/48s\n"
             "Change B03 target 30s runs 37/42/25s\n"
             "# Change B04 target 10s runs 99/99/99s\n"
             "Change B05 target 10s runs 99/99/99s tentative\n")
    # First sheet bands are 2, 0, 3. Second sheet has three ties in band 2.
    shifted = first.replace("Cue", "Café")
    revised = other.replace("target 30s runs 37/42/25s", "target 40s runs 59/62/60s")
    frames = ((first, other), (shifted, other), (shifted, revised),
              (other, first), (other, "", other))
    expected = (
        ((0, (78, 114), "A03"), (0, (4, 40), "A01"),
         (1, (0, 36), "B01"), (1, (37, 73), "B02")),
        ((0, (79, 115), "A03"), (0, (5, 41), "A01"),
         (1, (0, 36), "B01"), (1, (37, 73), "B02")),
        ((1, (74, 110), "B03"), (0, (79, 115), "A03"),
         (0, (5, 41), "A01"), (1, (0, 36), "B01")),
        ((1, (78, 114), "A03"), (0, (0, 36), "B01"),
         (0, (37, 73), "B02"), (0, (74, 110), "B03")),
        ((0, (0, 36), "B01"), (0, (37, 73), "B02"),
         (0, (74, 110), "B03"), (2, (0, 36), "B01")),
    )
    compare(frames, expected)


def independent(sheets):
    # Parse the generated log format by lines, using no regex or scoring code.
    entries = []
    for index, text in enumerate(sheets):
        pos = 0
        for line in text.split("\n"):
            if line.startswith("Change "):
                _, code, _, allowance, _, trials = line.split()
                a, b, c = map(int, trials[:-1].split("/"))
                typical = a + b + c - max(a, b, c) - min(a, b, c)
                margin = (int(allowance[:-1]) - typical) // 5
                entries.append((margin, index, (pos, pos + len(line)), code))
            pos += len(line) + 1
    return tuple(entry[1:] for entry in sorted(entries)[:4])


def main():
    title = example.label()
    assert type(title) is str and 1 <= len(title) <= 70
    assert all(c in ascii_letters + digits + " -" for c in title)
    hand_check()
    prior = {}
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed)
        assert streams["local"] != streams["turnover"]
        for name, payload in streams.items():
            assert type(payload) is tuple and 8 <= len(payload) <= 32
            assert payload != prior.get(name)
            prior[name] = payload
            for sheets in payload:
                assert type(sheets) is tuple and all(type(doc) is str for doc in sheets)
            size = len(repr(payload).encode("utf-8"))
            assert size < 2 * 2**20
            expected = tuple(map(independent, payload))
            compare(payload, expected)
            print(seed, name, len(payload), "frames", size, "payload bytes",
                  len(repr(expected).encode("utf-8")), "reply bytes")


if __name__ == "__main__":
    main()
