"""Pinned inputs and independent heading answers. Never import a timed implementation."""
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent
PRIOR = {
    "headings/oracle.py": "bd9f12d633fecd6fd87fe20e583245910380cfa357e86515e7b832043d8fd793",
    "headings/reference.py": "54283c9c30f147918992a6ea04cf20e1de3b07c6b234e9a9fb9072fd3d6bb3d2",
    "headings/entries/DL/candidate.py": "2b42aa92777a80a15ff727a4a47cc5b08066c5e1a3f2080d0a7b73ba0e0eb72e",
    "headings/selection.json": "931e63894d00ab02e2bc752fdc5d02f9b4488be297a7a5d2b1b81283e3936a7e",
    "headings/registration.json": "5eebf575a10b0e684f902e054a30951c58495ffef1c9fbce5ebd67bd196409f8",
    "heading-cases/registration.json": "573a519b4a7910b6500f7a7058ea71fdf63b134bcae837ac98db5bef8d59a995",
    "real-docs/corpus.json": "b6514227dadec59d71395b2720af5198504e0d3ba1c07889a1832f2cb2d3cf87",
    "real-docs/corpus.py": "5f3e6e152b8b6873a7ef42f52b255d9353966864e716b82f8b93ef16758216dd",
}
CODES = tuple("D"+chr(i) for i in range(65, 80))
PANELS = ("Transfer", "Stress", "Corners", "DA", "DF", "DM")


def need(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def wire(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def key(obj):
    return digest(wire(obj))


def encoded(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf8", "surrogatepass")


def blob(path):
    need(path.is_file() and path.resolve() == path, "expected an ordinary source file")
    return path.read_bytes()


def previous(name):
    raw = blob(BASE / name)
    need(digest(raw) == PRIOR[name], "prior source changed " + name)
    return raw


def helper(name):
    env = dict(__name__="pinned_helper", __file__=str(BASE / name))
    exec(compile(previous(name), "<pinned_helper>", "exec"), env)
    return env


def stress(scan):
    inventory = json.loads(previous("heading-cases/registration.json"))["record"]["cases"]
    pages = {}
    for code in CODES:
        record = inventory[code]
        raw = blob(BASE / "heading-cases" / "cases" / code / "case.json")
        need(digest(raw) == record["file"], "case changed " + code)
        obj = json.loads(raw)
        n = len(obj["cycle"].encode())
        k = (65536+n-1)//n
        text = obj["prefix"] + obj["cycle"]*k + obj["suffix"]
        need((k, digest(text.encode()), digest(encoded(scan(text)))) ==
             (record["repeats"], record["input"], record["answer"]), "stress data " + code)
        pages[code] = text
    return pages


def unique(pairs):
    result = dict(pairs)
    need(len(pairs) == len(result), "duplicate JSON key")
    return result


def corners(scan):
    pages, files = [], {}
    for code in CODES:
        raw = blob(ROOT / "cases" / (code+".json"))
        files[code] = digest(raw)
        obj = json.loads(raw, object_pairs_hook=unique)
        need(set(obj) == {"topic", "examples"} and type(obj["topic"]) is str and
             type(obj["examples"]) is list and obj["examples"], "case schema " + code)
        for i, example in enumerate(obj["examples"]):
            need(set(example) == {"text", "want"} and type(example["text"]) is str and
                 encoded(example["want"]) == encoded(scan(example["text"])),
                 f"case {code} example {i} differs from independent oracle")
            pages.append(example["text"])
    need(len(pages) == 95, "expected 95 corner cases")
    return tuple(pages), files


def identity(pages, answers):
    data = [text.encode("utf8", "surrogatepass") for text in pages]
    return dict(pages=len(pages), bytes=sum(map(len, data)), headings=sum(map(len, answers)),
                empty=answers.count(()), input=key([digest(raw) for raw in data]),
                answer=key([digest(encoded(rows)) for rows in answers]))


def prepare(sources=None):
    """Reconstruct all synthetic panels. Transfer needs local bytes only for live checks."""
    for path in PRIOR:
        previous(path)
    need(json.loads(previous("headings/selection.json"))["record"]["winner"] == "DL", "DL selection")
    old = json.loads(previous("headings/registration.json"))["record"]["cases"]
    inventory = json.loads(previous("real-docs/corpus.json"))["files"]
    names = [(p, h) for p, h in sorted(inventory.items()) if int(h, 16) % 3]
    prior = old["confirm"]
    need(len(names) == prior["pages"] == len(prior["rows"]) == 2003 and
         key(names) == prior["input"] and key([r[2] for r in prior["rows"]]) == prior["answer"] and
         sum(r[0] for r in prior["rows"]) == prior["bytes"] == 10_231_623 and
         sum(r[1] for r in prior["rows"]) == prior["headings"] == 7584 and
         sum(r[1] == 0 for r in prior["rows"]) == prior["empty"] == 2, "transfer metadata")
    info = {"Transfer": {k: v for k, v in prior.items() if k != "rows"}}
    oracle = helper("headings/oracle.py")
    scan = oracle["lines"]
    shared = stress(scan)
    short, files = corners(scan)
    probes = oracle["probes"]()
    need(len(probes) == 2253 and key(probes) == old["probe"]["input"] and
         digest(encoded(tuple(map(scan, probes)))) == old["probe"]["answer"], "prior qualification")
    inputs = dict(Stress=tuple(shared.values()), Corners=short, Probe=probes+short)
    for code in PANELS[3:]:
        inputs[code] = (shared[code],)
    if sources is not None:
        tree, repository = sources
        need(bool(tree) != bool(repository), "supply one --tree or --repository")
        documents = helper("real-docs/corpus.py")["documents"](tree, repository)
        inputs["Transfer"] = tuple(documents[name] for name, _ in names)
    jobs = {}
    for name, pages in inputs.items():
        answers = tuple(map(scan, pages))
        if name == "Transfer":
            rows = [[len(t.encode()), len(a), digest(encoded(a))] for t, a in zip(pages, answers)]
            need(rows == prior["rows"] and all(digest(t.encode()) == h for t, (_, h)
                 in zip(pages, names)), "transfer page or heading drift")
        else:
            info[name] = identity(pages, answers)
        jobs[name] = (pages, json.loads(encoded(answers).decode("utf8", "surrogatepass")))
    return info, files, jobs
