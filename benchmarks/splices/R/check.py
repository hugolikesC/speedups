"""Replay both exports and check the specialist on unrestricted byte strings."""

import random
from itertools import product

from workload import cases, merge, scan, special


def require(condition):
    if not condition:
        raise AssertionError("backup export check failed")


def check_value(engine, reply, doc, scanner=scan):
    expected = len(doc.split(b"\n")) - 1
    for answer in (reply, engine.value(), engine.value(), scanner(doc)):
        require(type(answer) is int and answer == expected)


def check_complete(doc, run):
    rows = doc.split(b"\n")
    require(rows.pop() == b"" and 2000 <= len(rows) <= 2999)
    for index, row in enumerate(rows, 1):
        key, status = row.rsplit(b"\t", 1)
        require(key == b"run-%02d\tfile-%05d" % (run, index))
        require(status and status != b"awaiting confirmation")


def check_exports(seed):
    state = random.getstate()
    samples = cases(seed)
    require(type(samples) is dict and list(samples) == ["backup-exports"])
    sample = samples["backup-exports"]
    require(type(sample) is tuple and len(sample) == 4)
    doc, scanner, combine, edits = sample
    repeat = cases(seed)["backup-exports"]
    require(random.getstate() == state and (doc, edits) == (repeat[0], repeat[3]))
    require(type(doc) is bytes and type(edits) is list and len(edits) == 80)
    engine = special(doc, scanner, combine)
    check_value(engine, engine.value(), doc, scanner)
    sizes = [len(doc)]
    counted = len(doc)
    imports = inserts = deletes = changes = 0
    for edit in edits:
        require(type(edit) is tuple and len(edit) == 3)
        a, b, patch = edit
        require(type(a) is type(b) is int and 0 <= a <= b <= len(doc))
        removed = b - a
        require(type(patch) is bytes and 0 < max(len(patch), removed) <= 512 * 1024)
        counted += len(patch) + min(removed, len(doc) - removed)
        if a == 0 and b == len(doc):
            check_complete(doc, imports)
            imports += 1
        elif a == b:
            require(patch.endswith(b"\n"))
            inserts += 1
        elif not patch:
            require(doc[a:b] == doc[b:b + removed])
            deletes += 1
        else:
            require(doc[a:b].endswith(b"\tawaiting confirmation\n"))
            require(doc[a:b].rsplit(b"\t", 1)[0] == patch.rsplit(b"\t", 1)[0])
            require(len(patch) != b - a)
            changes += 1
        left, right = doc[:a], doc[b:]
        doc = left + patch + right
        check_value(engine, engine.replace(a, b, patch), doc, scanner)
        merged = combine(combine(scanner(left), scanner(patch)), scanner(right))
        require(type(merged) is int and merged == scanner(doc))
        sizes.append(len(doc))
    check_complete(doc, imports)
    require((imports, inserts, deletes, changes) == (60, 5, 5, 10))
    require(1_000_000 <= sum(sizes) <= 20_000_000 and max(sizes) <= 512 * 1024)
    print(f"seed {seed}  {sum(sizes)} version bytes  {max(sizes)} peak  "
          f"{counted} bytes in specialist count ranges")
    return sizes


def check_boundaries():
    for doc in (b"", b"\n", b"\r\n\r\v\x00\x85\xff\n", bytes(range(256)), b"\n" * 33):
        expected = sum(x == 10 for x in doc)
        for a in range(len(doc) + 1):
            for b in range(a, len(doc) + 1):
                x, y, z = scan(doc[:a]), scan(doc[a:b]), scan(doc[b:])
                require(merge(merge(x, y), z) == merge(x, merge(y, z)) == expected)

    for n in range(5):
        for vals in product((0, 10), repeat=n):
            doc = bytes(vals)
            for a in range(n + 1):
                for b in range(a, n + 1):
                    for patch in (b"", b"\n", b"\x00", b"\n\n", b"\xff\n\r"):
                        engine = special(doc, scan, merge)
                        changed = engine.replace(a, b, patch)
                        check_value(engine, changed, doc[:a] + patch + doc[b:])
                        restored = engine.replace(a, a + len(patch), doc[a:b])
                        check_value(engine, restored, doc)


def check_interleaved(seed):
    rng = random.Random(seed)
    docs = [bytes(range(256))] * 2
    engines = [special(doc, scan, merge) for doc in docs]
    replies = []
    for turn in range(1500):
        i = rng.randrange(2)
        n = len(docs[i])
        a, b = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
        patch = rng.randbytes(rng.randrange(100)) + b"\n" * rng.randrange(5)
        if turn % 29 == 0:
            a, b, patch = 0, n, rng.randbytes(4096)
        elif turn % 7 == 0:
            b = a
        elif turn % 5 == 0:
            patch = b""
        docs[i] = docs[i][:a] + patch + docs[i][b:]
        reply = engines[i].replace(a, b, patch)
        expected = scan(docs[i])
        require(reply == expected)
        replies.append((reply, expected))
        if turn % 11 == 0 or turn == 1499:
            for engine, doc in zip(engines, docs):
                check_value(engine, engine.value(), doc)
    require(all(type(x) is int and x == expected for x, expected in replies))


if __name__ == "__main__":
    require(check_exports(1) != check_exports(2))
    check_boundaries()
    for seed in (1, 2):
        check_interleaved(seed)
    print("backup-exports checks passed")
