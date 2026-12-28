"""Input model, training streams, reference and untimed correctness challenges."""
from hashlib import sha256
from random import Random
import re

SEEDS = (117709637, 930846151)
PROFILES = ("ordinary", "adverse")
TOKEN = re.compile(rb"[a-zA-Z_][a-zA-Z0-9_]*")
RUN = re.compile(rb"[a-zA-Z_0-9]+")


class Violation(ValueError):
    pass


def require(test, why):
    if not test:
        raise Violation(why)


def check_input(sample, held):
    require(type(sample) is tuple and len(sample) == 3, "expected triple")
    vocab, k, docs = sample
    require(type(vocab) is tuple and all(type(v) is bytes and TOKEN.fullmatch(v)
                                        for v in vocab), "invalid vocabulary")
    require(len(set(vocab)) == len(vocab), "duplicate tokens")
    require(type(k) is int and 1 <= k <= len(vocab), "invalid k")
    require(type(docs) is tuple and docs and all(type(x) is bytes for x in docs),
            "invalid snapshots")
    if held:
        require(16 <= len(vocab) <= 768 and max(map(len, vocab)) <= 160,
                "vocabulary limits")
        require(20 <= len(docs) <= 44 and max(map(len, docs)) <= 100000
                and 60000 <= sum(map(len, docs)) <= 650000, "snapshot limits")


def reference(sample):
    vocab, k, docs = sample
    find_id = dict(zip(vocab, range(len(vocab)))).get
    answers = []
    for raw in docs:
        counts = [0] * len(vocab)
        for match in RUN.finditer(raw):
            i = find_id(match[0])
            if i is not None:
                counts[i] += 1
        # Stable reverse sort preserves ascending ID on ties, including zeros.
        order = sorted(range(len(vocab)), key=counts.__getitem__, reverse=True)
        answers.append(tuple(order[:k]))
    return tuple(answers)


def fingerprint(sample, answers):
    vocab, k, docs = sample
    source = sha256()
    for section in (vocab, docs):
        source.update(len(section).to_bytes(8, "big"))
        for value in section:
            source.update(len(value).to_bytes(8, "big"))
            source.update(value)
    source.update(k.to_bytes(8, "big"))
    ranks = sha256()
    for reply in answers:
        for i in reply:
            ranks.update(i.to_bytes(8, "big"))
    return dict(tokens=len(vocab), k=k, documents=len(docs), bytes=sum(map(len, docs)),
                rank_changes=sum(a != b for a, b in zip(answers, answers[1:])),
                source=source.hexdigest(), ranks=ranks.hexdigest())


def verify_reply(got, correct):
    require(type(got) is tuple and len(got) == len(correct)
            and all(type(x) is int for x in got) and got == correct, "wrong reply")


def probe(make):
    vocab = (b"foo", b"_", b"bar", b"Foo", b"foo3", b"_q", b"a", b"a" * 8201)
    separators = bytes(range(256))
    docs = [b"", b"9foo _foo foo3 foo", b"foo\0Foo\t_f\xffbar", separators,
            vocab[-1], vocab[-1][1:], vocab[-1] + b"foo", vocab[-1] + b" foo"]
    for cut in (32, 64, 128, 256, 512, 1024, 4096, 8192):
        flank = (b"bar foo " * (cut // 8))[:-2]
        docs.extend(flank + middle + flank for middle in
                    (b"o", b"o ", b"o9", b"o\x80", b"o\x80", b"\n", b"o"))
    rng = Random(426731)
    docs.extend(bytes(rng.choices(b"ab_9o f\xff\x00", k=i)) for i in range(80))
    docs = tuple(docs + docs[:4])
    instances = []
    for v, k in ((vocab, 1), (vocab[::-1], 3), (vocab, len(vocab)), ((b"a",), 1)):
        instances.append((make(v, k), reference((v, k, docs))))
    old = []
    for j, doc in enumerate(docs):
        for fn, answers in instances:
            reply = fn(doc)
            verify_reply(reply, answers[j])
            old.append((reply, answers[j]))
    for reply, correct in old:
        verify_reply(reply, correct)


def development(snapshots):
    """Known history and five synthetic edit patterns, all vocabulary pre-supplied."""
    docs = tuple(snapshots())
    vocab = tuple(sorted(set(re.findall(rb"\b[A-Za-z_]\w*\b", docs[0]))))
    yield "history", (vocab, 8, docs)
    rng = Random(601117)
    words = [f"field_{i}".encode() for i in range(601)]
    rng.shuffle(words)
    vocab = tuple(words)

    def paragraph(n):
        return b" ".join(rng.choices(words + [b"untracked"] * 100, k=n))

    # Sparse local edits in otherwise stable configuration exports.
    doc = paragraph(1350)
    docs = []
    for j in range(30):
        pos = rng.randrange(len(doc) - 20)
        doc = doc[:pos] + rng.choice(vocab[:30]) + doc[pos + 7:]
        docs.append(doc)
    yield "patch", (vocab, 12, tuple(docs))

    # Sliding log window with two evictions and three appends per update.
    lines = [paragraph(24) for _ in range(30)]
    docs = []
    for j in range(26):
        lines = lines[2:] + [paragraph(24) for _ in range(3)]
        docs.append(b"\n".join(lines))
    yield "log", (vocab[:83], 6, tuple(docs))

    # Dashboard refreshed more frequently than the source.
    docs = []
    for j in range(27):
        if j % 3 == 0:
            doc = paragraph(500)
        docs.append(doc)
    yield "poll", (vocab[:46], 3, tuple(docs))

    # Full replacement, binary separators, a wide vocabulary and large k.
    docs = tuple(b"\x80".join(paragraph(22) for _ in range(32)) for _ in range(20))
    yield "replace", (vocab, 480, docs)

    # Short form fields with many zero ties, often larger k than active vocabulary.
    docs = tuple(b":".join(rng.choices(words[:22], k=j % 13)) for j in range(40))
    yield "form", (vocab[:22], 22, docs)
