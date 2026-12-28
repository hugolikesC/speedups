"""Regenerate public pages and independently validate each trusted transfer."""

from collections import namedtuple
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import re
import sys

import fixtures
from patterns import LINK, need, reference, signature, stamp
import preflight

CODES = tuple(("" if n < 26 else chr(64+n//26)) + chr(65+n%26) for n in range(99))
KINDS = ("ordinary", "adverse")
Job = namedtuple("Job", "spec docs expected info")


def pattern_label(label):
    return type(label) is str and len(label) <= 80 and re.fullmatch("[a-z0-9]+(?:-[a-z0-9]+)*", label)


def prepare(sample, historical=False):
    if historical:
        need(sample[:3] == LINK, "wrong original pattern")
    else:
        preflight.shape(sample)
    spec, docs = sample[:3], sample[3]
    count, blocked = preflight.positions(*sample, historical=historical)
    regular = reference(*spec)
    expected = tuple(tuple(signature(m) for m in regular.finditer(doc)) for doc in docs)
    matches = sum(map(len, expected))
    need(1 <= matches <= count-blocked, "match count")
    if not historical:
        need(matches <= 2048, "match count")
    info = dict(pattern=stamp(spec), inputs=stamp(sample), answers=stamp(expected),
                kind=type(spec[0]).__name__, documents=len(docs), units=sum(map(len, docs)),
                positions=count, blocked=blocked, matches=matches, captures=regular.groups)
    return Job(spec, docs, expected, info)


def history(key, repo):
    with fixtures.fixture(key, repo) as root:
        _, meta, _ = fixtures.describe(key, root)
        need(fixtures.digest(meta) == fixtures.EXPECTED[key], "public fixture drift")
        docs = tuple(page.read_text(encoding="utf-8") for page in fixtures.pages(root))
    return prepare((*LINK, docs), historical=True)


def load_app(code, path, pin, seeds):
    """Load the exact pinned bytes. No application is loaded at enrollment."""
    raw = path.read_bytes()
    need(sha256(raw).hexdigest() == pin, "application source drift")
    key = "_guarded_case_" + code
    spec = spec_from_file_location(key, path)
    module = module_from_spec(spec)
    sys.modules[key] = module
    stage = "source"
    try:
        exec(compile(raw, str(path), "exec", dont_inherit=True), module.__dict__)
        label = module.label()
        stage = "label"
        need(pattern_label(label) and label == module.label(), "label")
        prepared = {}
        common = None
        previous = {}
        for seed in seeds:
            stage = str(seed)
            generated = module.cases(seed)
            again = module.cases(seed)
            for rows in (generated, again):
                need(type(rows) is dict and tuple(rows) == KINDS, "case keys")
            for kind in KINDS:
                stage = f"{seed}/{kind}"
                sample = generated[kind]
                preflight.shape(sample)
                preflight.shape(again[kind])
                need(sample == again[kind], "nondeterministic input")
                if common is None:
                    common = sample[:3]
                need(sample[:3] == common, "changed pattern")
                job = prepare(sample)
                need(job.info["inputs"] != previous.get(kind), "unchanged seed input")
                previous[kind] = job.info["inputs"]
                prepared[stage] = job
        return label, prepared
    except (Exception, SystemExit) as exc:
        detail = str(exc) if type(exc) is ValueError else type(exc).__name__
        return {"rejected": stage, "reason": re.sub(r"[^a-zA-Z0-9 -]", "-", detail)[:80] or "error"}
    finally:
        del sys.modules[key]
