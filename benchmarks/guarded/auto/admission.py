"""Trusted application shape, finite-regex admission and independent reference."""

from collections import namedtuple
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import re
import sys

from patterns import need, signature, stamp
import preflight as pf

CODES = tuple(("" if n < 26 else chr(64+n//26)) + chr(65+n%26) for n in range(99))
FAMILIES = ("Boundary", "Assertions", "Control")
KINDS = ("ordinary", "adverse")
FLAGS = int(re.M | re.S | re.I | re.A)
LOOK = ("(?<=", "(?<!", "(?=", "(?!")
LIMIT = 4_000_000
Job = namedtuple("Job", "source flags docs expected meta")


def family(code):
    return FAMILIES[CODES.index(code) % 3]


def label_ok(value):
    return type(value) is str and len(value) <= 80 and re.fullmatch("[a-z0-9]+(?:-[a-z0-9]+)*", value)


class Parser(pf.Parser):
    """Reuse the finite scanner with the actual flags on every atom."""

    def __init__(self, source, flags):
        super().__init__(source)
        self.flags = flags

    def atom(self):
        start = self.i
        atom = super().atom()
        match = re.compile(self.raw[start:self.i], self.flags).match
        return pf.Atom(match, atom.low, atom.paths)

    def plain_run(self, offset):
        # Independent lexical diagnostic. Never pass a boundary to the optimizer.
        self.i = offset
        while self.i < len(self.raw):
            c = self.s[self.i]
            if c in ".^$[()|":
                break
            if c == "\\" and self.s[self.i+1] in "AbBZzdDsSwW":
                break
            start = self.i
            if self.atom().low is not None:
                self.i = start
                break
        return self.raw[offset:self.i]

    def parts(self):
        components = []
        while True:
            opening = next((s for s in LOOK if self.s.startswith(s, self.i)), None)
            if opening is None:
                break
            self.i += len(opening)
            start = self.i
            body = self.sequence()
            need(self.i-start <= 96 and self.take(")"), "assertion length or syntax")
            components.append(body)
            need(len(components) <= 4, "assertion count")
        cut = self.i
        nodes = self.sequence()
        need(self.i == len(self.raw), "ungrouped alternative or closing group")
        boundary = self.s.startswith((r"\b", r"\B")) or (self.s.startswith("^") and self.flags & re.M)
        if self.s.startswith((r"\b", r"\B", r"\A")):
            cut = 2
        elif self.s.startswith("^"):
            cut = 1
        literal = self.plain_run(cut)
        role = "Control"
        if literal and not self.flags & re.I:
            if boundary:
                role = "Boundary"
            elif len(components) >= 2:
                role = "Assertions"
        return components + [nodes], literal, role


def permitted(nodes, width, docs):
    # For each lookaround body and the consuming branch, consider all
    # possible starts, even those that an earlier test would have excluded.
    if pf.paths(nodes) * (width + 1) * sum(len(s)+1 for s in docs) <= LIMIT:
        return
    budget = [LIMIT]
    for doc in docs:
        for start in range(len(doc)+1):
            pf.accepts(nodes, doc, start, budget)


def shape(item):
    need(type(item) is tuple and len(item) == 3, "case shape")
    source, flags, docs = item
    need(type(source) in (str, bytes) and 1 <= len(source) <= 384, "source")
    need(type(flags) is int and flags & ~FLAGS == 0, "flags")
    need(type(docs) is tuple and 1 <= len(docs) <= 64
         and all(type(doc) is type(source) for doc in docs), "document inventory")
    need(1024 <= len(docs[0]) <= 8192 and 16_384 <= sum(map(len, docs)) <= 65_536, "input size")


def oracle(source, flags, docs, direct):
    expected = tuple(tuple(signature(m) for m in direct.finditer(doc)) for doc in docs)
    need(all(spans[0][0] < spans[0][1] for row in expected for spans, *_ in row), "empty match")
    meta = dict(pattern=stamp((source, flags)), kind=type(source).__name__, flags=flags,
                first_input=stamp(docs[0]), inputs=stamp(docs), answers=stamp(expected),
                documents=len(docs), units=sum(map(len, docs)), first_units=len(docs[0]),
                matches=sum(map(len, expected)), first_matches=len(expected[0]), groups=direct.groups)
    return Job(source, flags, docs, expected, meta)


def windows(job):
    n = len(job.docs[0])
    first_spans = job.expected[0][0][0]
    start = first_spans[0][0]
    return ((0, n//2), (1, n//2), (start, n), (n//2, n))


def fullmatch_budget(job, nodes):
    # An early search success may leave exponentially many alternatives
    # if a trailing end-of-input check forces that success to backtrack.
    if pf.paths(nodes) * (len(job.source)+2) * len(windows(job)) <= LIMIT:
        return
    end = rb"\Z" if type(job.source) is bytes else r"\Z"
    anchored = nodes + (pf.Atom(re.compile(end).match, None, 1),)
    budget = [LIMIT]
    for pos, stop in windows(job):
        pf.accepts(anchored, job.docs[0][:stop], pos, budget)


def prepare(item):
    shape(item)
    source, flags, docs = item
    components, literal, role = Parser(source, flags).parts()
    direct = re.compile(source, flags)
    need(direct.groups <= 6, "capture count")
    # The short-window differential test also uses this truncated subject.
    guarded_docs = docs + (docs[0][:len(docs[0])//2],)
    for part in components:
        permitted(part, len(source), guarded_docs)
    starts = None
    if literal:
        left, right = (b"(?=", b")") if type(source) is bytes else ("(?=", ")")
        probe = re.compile(left + literal + right, flags)
        starts = sum(1 for doc in docs for _ in probe.finditer(doc))
        need(starts <= 16_384, "literal frequency")
    job = oracle(source, flags, docs, direct)
    need(1 <= job.meta["first_matches"] <= 256 and job.meta["matches"] <= 1024, "match count")
    fullmatch_budget(job, components[-1])
    job.meta.update(starts=starts, shape=role)
    return job


def load(path, code, pin, seeds):
    if pin is None:
        return {"missing": True}
    source = path.read_bytes()
    need(sha256(source).hexdigest() == pin, "application source drift")
    key = "_auto_rx_" + code
    spec = spec_from_file_location(key, path)
    app = module_from_spec(spec)
    sys.modules[key] = app
    stage = "source"
    try:
        exec(compile(source, str(path), "exec", dont_inherit=True), app.__dict__)
        stage = "label"
        label = app.label()
        need(label_ok(label) and label == app.label(), "application label")
        bundle, seen, pattern = {}, {}, None
        for seed in seeds:
            stage = str(seed)
            first, second = app.cases(seed), app.cases(seed)
            for cases in (first, second):
                need(type(cases) is dict and tuple(cases) == KINDS, "case names")
            for kind in KINDS:
                stage = f"{seed}/{kind}"
                item = first[kind]
                shape(item)
                shape(second[kind])
                need(item == second[kind], "unstable input")
                if pattern is None:
                    pattern = item[:2]
                need(pattern == item[:2], "pattern changed")
                need(seen.get(kind) != item[2][0], "first document unchanged")
                seen[kind] = item[2][0]
                bundle[stage] = prepare(item)
        return label, bundle
    except (Exception, SystemExit) as exc:
        detail = str(exc) if type(exc) is ValueError else type(exc).__name__
        return {"rejected": stage, "reason": re.sub(r"[^a-zA-Z0-9 -]", "-", detail)[:80] or "error"}
    finally:
        del sys.modules[key]
