"""Build the application inputs from a pinned public Markdown tree, without network access."""
from pathlib import Path
from importlib.util import module_from_spec, spec_from_file_location
from urllib.parse import unquote
from hashlib import sha256
import posixpath
import re
import subprocess
import sys
import os

HERE = Path(__file__).resolve().parent
REVISION = "d29225ad86235f56f2bc1db361702325cbd80742"
CASES = {"rect": ["CR", "V", "AN", "BH", "BQ", "BY"],
         "text": ["CI", "D", "AA", "AS", "BJ", "BT"],
         "reach": ["CJ", "G", "AE", "AY", "BO", "BU"],
         "span": ["CO", "R", "AM", "BD", "BP", "BW"]}


def git(*args, payload=None):
    env = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="")
    return subprocess.check_output(["git", *args], cwd=HERE, env=env, input=payload)


def documents():
    revision = git("rev-parse", "--verify", REVISION+"^{commit}").decode().strip()
    if revision != REVISION:
        raise ValueError("wrong commit")
    paths = sorted(s for s in git("ls-tree", "-rz", "--full-tree", "--name-only", REVISION).decode().split("\0")
                   if s.endswith(".md"))
    if len(paths)!=3439:
        raise ValueError("unexpected tree")
    ids = {p:i for i,p in enumerate(paths)}
    payload = "".join(f"{revision}:{p}\n" for p in paths).encode()
    import io
    content = io.BytesIO(git("cat-file", "--batch", payload=payload))
    docs = []
    for p in paths:
        oid, typ, n = content.readline().split()
        raw = content.read(int(n))
        if typ != b"blob" or len(raw)!=int(n) or content.read(1)!=b"\n":
            raise ValueError("tree read")
        text = raw.decode("utf-8")
        links = set()
        for item in re.findall(r"\]\(([^)\s]*)\)", text):
            target = unquote(item.partition("#")[0].partition("?")[0])
            if not target or target.startswith("/") or ":" in target:
                continue
            full = posixpath.normpath(posixpath.join(posixpath.dirname(p),target))
            if full not in ids:
                full = posixpath.join(full, "README.md")
            if full in ids:
                links.add(ids[full])
        docs.append((p, raw, tuple(sorted(links))))
    if content.read(1):
        raise ValueError("extra data")
    return tuple(docs)


def application(kind, code):
    if code not in CASES[kind]:
        raise ValueError("unknown case")
    path = HERE / kind / code / "workload.py"
    spec = spec_from_file_location("corpus_" + code, path)
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.build


def inputs(docs):
    sys.path.insert(0, str(HERE.parent))
    import wire
    import check
    import direct
    seq = 0
    for kind, codes in CASES.items():
        for code in codes:
            data, reqs = application(kind, code)(docs)
            encoded = wire.encode(kind, data, reqs)
            if not check.same((kind, data, reqs), wire.decode(encoded)):
                raise ValueError((kind,code,"types"))
            if not reqs or len(reqs)>1024:
                raise ValueError((kind,code,"query count"))
            expected = wire.output(kind,direct.SOLVE[kind](data,reqs))
            yield dict(number=seq,kind=kind,app=code,n=len(data),q=len(reqs),
                       input=sha256(encoded).hexdigest(),answer=sha256(expected).hexdigest()),encoded,expected
            seq += 1


if __name__ == "__main__":
    pages=documents()
    print(len(pages),"documents",sum(len(t) for _,t,_ in pages),"bytes",sum(len(ls) for _,_,ls in pages),"links")
    for rec, _, _ in inputs(pages):
        print(rec["number"],rec["kind"],rec["app"],rec["n"],rec["q"],rec["input"][:12],flush=True)
