"""Time the unindexed search command and five independent comparisons."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from random import Random
from statistics import median
from subprocess import run, PIPE
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"choice"))
from folders import inputs
from documents import transfer, stamp, REV

PROGRAMS = ("speedfind","original","writer","trie","pairs","ac-control")
BLOCKS = 5
SETS = {"project":(1,8,64,192,1024), "folders":(8,64,256,1024)}


def identity_check(identity):
    for turn in (1,2):
        path=HERE.parent/f"measurements/command-{turn}.jsonl"
        old=json.loads(path.read_bytes().splitlines()[0])["identity"]
        for key in ("original","trie","pairs","ac-control"):
            assert identity[key] == old["speedfind" if key=="original" else key]


def sources():
    for stage,group,key,files,words in transfer():
        yield "project",group,key,files,words
    for meta,files,terms in inputs():
        yield "folders",meta[1],meta[2],files,terms


def tasks(answers=True):
    jobs = []
    for stage,group,key,files,words in sources():
        assert all(b"\n" not in w and b"\r" not in w for w in words)
        tag = [stage, group, key, len(words), len(files), stamp(files), stamp(words)]
        raw = None
        if answers:
            rows = [[j + 1 for j,w in enumerate(words) if w in f] for f in files]
            raw = (json.dumps(rows, separators=(",", ":")) + "\n").encode("ascii")
            tag.append(sha256(raw).hexdigest())
        jobs.append((tag,files,words,raw))
        if answers and len(jobs)%49==0:
            print("Computed reference answers through job",len(jobs),flush=True)
    assert len(jobs)==196
    return jobs


def plan(turn, jobs):
    rng = Random(88257831)
    result = []
    for i in range(len(jobs)):
        order = []
        for _ in range(BLOCKS):
            block = list(range(len(PROGRAMS)))
            rng.shuffle(block)
            order.extend(block)
        result.append((i, order if turn == 1 else order[::-1]))
    rng.shuffle(result)
    return result if turn == 1 else result[::-1]


def materialise(folder, jobs):
    groups, inputs = {}, {}
    for i, (tag, files, words, _) in enumerate(jobs):
        group = tag[1] if tag[0]=="project" else tag[1]+"-"+str(tag[3])
        if group not in groups:
            names = []
            for j, data in enumerate(files):
                name = f"{group}-{j}.dat"
                (folder / name).write_bytes(data)
                names.append(name)
            groups[group] = names
        query = f"terms-{i}.txt"
        (folder / query).write_bytes(b"\n".join(words)+b"\n")
        inputs[i] = [query, *groups[group]]
    assert sum(map(len,groups.values())) == 243 + 24*(12+384+16+96)
    return inputs


def record(bindir, dest):
    binaries = [(bindir / p).resolve() for p in PROGRAMS]
    identity = {p.name:sha256(p.read_bytes()).hexdigest() for p in binaries}
    identity_check(identity)
    jobs = tasks()
    env = dict(os.environ, GOMAXPROCS="1")
    dest.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        inputs = materialise(folder, jobs)
        for turn in (1, 2):
            path = dest / f"stream-{turn}.jsonl"
            with path.open("x", encoding="ascii") as file:
                header = dict(turn=turn, programs=PROGRAMS, identity=identity, source=REV,
                              cpu=platform.machine(), system=platform.system(), blocks=BLOCKS)
                print(json.dumps(header), file=file, flush=True)
                for j, (i, order) in enumerate(plan(turn,jobs)):
                    tag, _, _, want = jobs[i]
                    times = []
                    for k in order:
                        cmd = [str(binaries[k]), *inputs[i]]
                        start = perf_counter_ns()
                        proc = run(cmd, cwd=folder, stdin=None, stdout=PIPE, stderr=PIPE, env=env)
                        elapsed = perf_counter_ns() - start
                        assert not proc.returncode and not proc.stderr and proc.stdout == want, (
                            tag[:3], PROGRAMS[k], proc.returncode, proc.stderr[:250], proc.stdout[:90])
                        assert elapsed > 0
                        times.append(elapsed)
                    print(json.dumps([tag,times], separators=(",",":")), file=file, flush=True)
                    if (j + 1) % 20 == 0:
                        print("Checked through job", j + 1, "in pass", turn, flush=True)
        assert identity == {p.name:sha256(p.read_bytes()).hexdigest() for p in binaries}


def replay():
    jobs = tasks(False)
    expected={}
    heads = []
    tables = []
    for turn in (1,2):
        saved = (HERE / f"measurements/stream-{turn}.jsonl").read_bytes().splitlines()
        h = json.loads(saved[0])
        assert h["source"] == REV and h["turn"] == turn and tuple(h["programs"]) == PROGRAMS
        assert h["system"] == "Darwin" and h["cpu"] == "arm64" and h["blocks"] == BLOCKS
        assert tuple(h["identity"]) == PROGRAMS and len(set(h["identity"].values())) == len(PROGRAMS)
        assert all(len(bytes.fromhex(v)) == 32 for v in h["identity"].values())
        identity_check(h["identity"])
        table = {}
        for (i, order), line in zip(plan(turn, jobs), saved[1:], strict=True):
            tag, times = json.loads(line)
            assert jobs[i][0] == tag[:-1] and len(times) == len(order)
            assert len(bytes.fromhex(tag[-1]))==32 and expected.setdefault(i,tag[-1])==tag[-1]
            assert all(type(v) is int and v > 0 for v in times)
            key = tuple(tag[:4])
            assert key not in table
            table[key] = {p: median(v for m,v in zip(order,times) if m == k)
                          for k,p in enumerate(PROGRAMS)}
        assert len(table) == 196
        tables.append(table)
        heads.append(h)
    assert heads[0] == dict(heads[1], turn=1)
    return heads[0],tables


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("bin", type=Path)
    p.add_argument("dest", type=Path)
    args = p.parse_args()
    record(args.bin, args.dest)
