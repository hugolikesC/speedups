"""Compare every answer with a direct byte-by-byte table walk."""

from random import Random

from workload import cases, special


def walk(doc, transitions, costs):
    state = score = 0
    for byte in doc:
        score += costs[state][byte]
        state = transitions[state][byte]
    return state, score


def check_tables(transitions, costs):
    for table in (transitions, costs):
        assert type(table) is tuple and len(table) == 8
        for row in table:
            assert type(row) is tuple and len(row) == 256
            assert all(type(value) is int for value in row)
    for state in range(8):
        for byte in range(256):
            if byte == 9:
                want = 0, 8 - state
            elif byte in (10, 13):
                want = 0, 0
            else:
                want = (state + 1) % 8, 0
            assert (transitions[state][byte], costs[state][byte]) == want


def same(got, want):
    assert type(got) is tuple and len(got) == 2
    assert type(got[0]) is type(got[1]) is int
    assert got == want, (got, want)


def verify(counter, result, doc, tables):
    want = walk(doc, *tables)
    same(result, want)
    same(counter.value(), want)
    same(counter.value(), want)
    return want


def generated(seed):
    sample = cases(seed)
    assert type(sample) is dict and tuple(sample) == ("timetable-tabs",)
    assert sample == cases(seed)
    item = sample["timetable-tabs"]
    assert type(item) is tuple and len(item) == 4
    initial, transitions, costs, edits = item
    tables = transitions, costs
    check_tables(*tables)
    assert type(initial) is bytes and len(initial) <= 256 * 1024
    assert type(edits) is list and 56 <= len(edits) <= 104
    doc = initial
    counter = special(doc, *tables)
    first = counter.value()
    want = verify(counter, first, doc, tables)
    retained = [(first, want)]
    total = budget = len(doc)
    kinds = set()
    changed = ordinary = 0
    for edit in edits:
        assert type(edit) is tuple and len(edit) == 3
        start, stop, data = edit
        assert type(start) is type(stop) is int and 0 <= start <= stop <= len(doc)
        assert type(data) is bytes and len(data) <= 256 * 1024
        kinds.add((start < stop, bool(data)))
        removed = doc[start:stop]
        assert removed != data
        if any(b in removed or b in data for b in (9, 10, 13)):
            # At most seven preceding bytes and eight trailer bytes per side.
            budget += len(removed) + len(data) + 30
        else:
            ordinary += 1
        doc = doc[:start] + data + doc[stop:]
        assert len(doc) <= 256 * 1024
        total += len(doc)
        old = want
        got = counter.replace(*edit)
        want = verify(counter, got, doc, tables)
        changed += want != old
        retained.append((got, want))
    assert {(True, False), (False, True), (True, True)} <= kinds
    assert 2_000_000 <= total <= 12_000_000
    assert 0 < changed < len(edits) and 0 < ordinary < len(edits)
    # Check the completed export after repairing the imported separators.
    rows = doc.splitlines()
    assert rows[0] == b"Service\tDepart\tDestination\tBay\tNotes"
    assert rows[-1] == b"Export\tDraft\tready"
    assert all(row.count(b"\t") == 4 for row in rows[1:-1])
    assert len({row.partition(b"\t")[0] for row in rows[1:-1]}) == len(rows) - 2
    del counter
    for result, expected in retained:
        same(result, expected)
    print(f"seed {seed}   edits {len(edits)}   ordinary {ordinary}"
          f"   changed answers {changed}   document bytes {total}"
          f"   expansion input bound {budget}")
    return item


def contexts(tables):
    # Each incoming residue, distance to the next reset and reset type.
    for incoming in range(8):
        left = b"\xff\t" + b"x" * incoming
        for distance in range(8):
            for event in (b"", b"\rA", b"\n\t", b"\tA"):
                right = b"." * distance + event
                counter = special(left + right, *tables)
                start = stop = len(left)
                for part in (b"B", b"\xff\x00", b"\t", b"\t\tW", b"\r\n", b""):
                    result = counter.replace(start, stop, part)
                    verify(counter, result, left + part + right, tables)
                    stop = start + len(part)


def blocks(tables):
    for back in range(8):
        # The first proposed cut falls 'back' ordinary bytes past the tab.
        doc = b"a" * (16_383 - back) + b"\t" + b"x" * back + b"\t\r\n" + b"." * 160
        counter = special(doc, *tables)
        verify(counter, counter.value(), doc, tables)
        for start, stop, data in ((3, 16_386, b"\t" * 33_000),
                                  (2, 33_003, b"x" * 40_000),
                                  (5, 16_385, b"\r\n\t"),
                                  (1, 2, b""), (0, 0, b"\xff\t")):
            assert 0 <= start <= stop <= len(doc)
            doc = doc[:start] + data + doc[stop:]
            verify(counter, counter.replace(start, stop, data), doc, tables)
    # Exercise the two sides of the large-deletion threshold with a
    # nonzero incoming column and a surviving distant tab.
    for step in (-1, 0, 1):
        doc = b"x" * 17 + b"\t" * 32_740 + b"." * 32_777 + b"\tZ"
        counter = special(doc, *tables)
        start = 7
        stop = start + len(doc) // 2 + step
        data = b"A" * 16_383 + b"\t\n"
        result = counter.replace(start, stop, data)
        verify(counter, result, doc[:start] + data + doc[stop:], tables)


def interleaved(seed, tables):
    rng = Random(seed)
    docs = [bytes(range(256)), b""]
    counters = [special(doc, *tables) for doc in docs]
    retained = []
    for counter, doc in zip(counters, docs):
        verify(counter, counter.value(), doc, tables)
    for i in range(512):
        slot = i % 2
        doc, counter = docs[slot], counters[slot]
        n = len(doc)
        start = rng.randrange(n + 1)
        stop = rng.randrange(start, n + 1)
        step = (i // 2) % 32
        if step == 0:
            start, stop, data = 0, n, b""
        elif step == 1:
            start, stop, data = 0, 0, b"Z" * 4097
        elif step == 2:
            start, stop, data = 0, 0, b"\t"
        elif step in (3, 4):
            start, stop, data = n, n, b"\r\n"
        elif step == 5:
            start, stop, data = 1, n, b"\x00\xff"
        elif step == 6:
            start, stop, data = 0, n, doc
        elif step == 7:
            stop, data = start, b""
        else:
            data = rng.choice((b"", b"\r", b"\n", b"\t", b"\t\t", b"   ",
                               rng.randbytes(rng.randrange(384))))
        docs[slot] = doc[:start] + data + doc[stop:]
        result = counter.replace(start, stop, data)
        want = verify(counter, result, docs[slot], tables)
        retained.append((result, want))
        same(counters[1 - slot].value(), walk(docs[1 - slot], *tables))
    del counter, counters
    for result, want in retained:
        same(result, want)


def main():
    if not __debug__:
        raise RuntimeError("Run the checks with assertions enabled.")
    first = generated(1)
    second = generated(2)
    assert first[0] != second[0] and first[3] != second[3]
    assert first[1:3] == second[1:3]
    tables = first[1:3]
    contexts(tables)
    blocks(tables)
    for seed in (1, 2):
        interleaved(seed, tables)
    print("All tab-stop checks passed.")


if __name__ == "__main__":
    main()
