"""Check both published streams independently of the measured methods."""

from collections import Counter
from hashlib import sha256
from html import escape
from io import BytesIO
from keyword import iskeyword
import re
from tokenize import NAME, tokenize

import cases as inputs


DIGESTS = {
    131047: {
        "transfer-doc-links": "71f5c79d30474d56b5d2b403bf54367c1162888a7f5b5d062a6818a3455ab4e6",
        "transfer-name-snippets": "4152a704519eb1d2cf05c821f7fe3e19ad56381e761fc23029e35405c69aa0a0",
    },
    700823: {
        "transfer-doc-links": "eb5772c34dd31f1c1dc1681aec1c65eb0f07767b15a8849c15934d323f480a76",
        "transfer-name-snippets": "3070a662d30ae35f30e74f6e35c2a947fb788f59821c5118326948fde13d438f",
    },
}


def fingerprint(batches, truth):
    """Match the parent runner's length-prefixed, type-tagged encoding."""
    h = sha256()

    def add(data):
        h.update(len(data).to_bytes(8, "big"))
        h.update(data)

    for row, replies in zip(batches, truth, strict=True):
        h.update(len(row).to_bytes(8, "big"))
        for key, reply in zip(row, replies, strict=True):
            add(key.encode("utf-8", "surrogatepass"))
            add(type(reply).__name__.encode())
            if type(reply) is int:
                add(hex(reply).encode())
            elif type(reply) is str:
                add(reply.encode("utf-8", "surrogatepass"))
            else:
                raise TypeError("Unexpected response type")
    return h.hexdigest()


def references():
    masks, names, counts = {}, {}, Counter()
    bit = 1
    for path, digest in inputs.PINS.items():
        raw = (inputs.ROOT / path).read_bytes().replace(b"\r\n", b"\n")
        assert sha256(raw).hexdigest() == digest
        text = raw.decode("utf-8")
        if path.endswith(".md"):
            body = re.split(r"(?m)^## (?:Interpret the measurements|Reproduce the comparison)", text)[0]
            for term in set(re.findall("[a-z][a-z0-9_]{2,}", body.lower())):
                masks[term] = masks.get(term, 0) | bit
            bit *= 2
        else:
            lines = text.splitlines()
            for t in tokenize(BytesIO(raw).readline):
                if t.type == NAME and not iskeyword(t.string):
                    counts[t.string] += 1
                    line, col = t.start
                    names.setdefault(t.string, (path, line, col, lines[line-1].rstrip()))

    answers = {}
    for key, (path, line, start, source) in names.items():
        end = start+len(key)
        assert source[start:end] == key
        highlighted = (escape(source[:start]) + "<mark>" + escape(key)
                       + "</mark>" + escape(source[end:]))
        answers[key] = (f'<a href="{path}#L{line}" data-count="{counts[key]}">'
                        f'<code>{highlighted}</code></a>')
    return {
        "transfer-doc-links": (masks, None, (9, 780, 518, 0)),
        "transfer-name-snippets": (answers, counts, (58, 2387, 350, 1206)),
    }


def main():
    if not __debug__:
        raise SystemExit("Run without -O to enable checks")
    refs = references()
    for seed in (131047, 700823):
        streams = list(inputs.cases(seed))
        assert [name for name, _, _ in streams] == list(refs)
        for name, fn, rows in streams:
            expected, frequencies, profile = refs[name]
            assert type(rows) is list and all(type(row) is list and row for row in rows)
            assert len({id(row) for row in rows}) == len(rows)
            assert all(type(k) is str for row in rows for k in row)
            actual = Counter(key for row in rows for key in row)
            assert set(actual) == set(expected)
            if frequencies is not None:
                assert actual == frequencies
            stats = (len(rows), sum(map(len, rows)), len(actual),
                     sum(len(row)-len(set(row)) for row in rows))
            assert stats == profile, (name, stats)
            truth = [[expected[k] for k in row] for row in rows]
            before = [row.copy() for row in rows]
            for batch, replies in zip(rows, truth):
                for key, correct in zip(batch, replies):
                    value = fn(key)
                    assert type(value) is type(correct) and value == correct
            assert rows == before
            assert all(fn(key) == expected[key] for key in reversed(actual))
            digest = fingerprint(rows, truth)
            assert digest == DIGESTS[seed][name]
            print(seed, name, *stats, digest)


if __name__ == "__main__":
    main()
