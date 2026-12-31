"""Check the published executable on public documents and method-specific stress examples."""
import argparse
import importlib.util
import json
from pathlib import Path
import platform
import random
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE/"corpus")]
import audit
import check
import confirm
import direct
import pages
import wire

REVIEWS = {"rect": ["AN", "BH", "BQ", "BY", "CR", "V"],
           "text": ["AA", "AS", "BJ", "BT", "CI", "D"],
           "reach": ["AE", "AY", "BO", "BU", "CJ", "G"],
           "span": ["AM", "BD", "BP", "BW", "CO", "R"]}
NATIVE = {"rect": ["BW", "CO", "R", "AM", "BD", "BP"],
          "text": ["BY", "CR", "V", "AN", "BH", "BQ"],
          "reach": ["BT", "CI", "D", "AA", "AS", "BJ"],
          "span": ["BU", "CJ", "G", "AE", "AY", "BO"]}


def full_inputs():
    docs=pages.documents()
    for rec,raw,expected in pages.inputs(docs):
        rec["set"]="corpus"
        yield rec, raw, expected
    for kind, codes in REVIEWS.items():
        for idx, code in enumerate(codes):
            path = HERE/"reviews"/kind/code/"worst.py"
            spec = importlib.util.spec_from_file_location("stress_"+code,path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            data,qs = mod.example(4096)
            raw=wire.encode(kind,data,qs)
            assert check.same((kind,data,qs),wire.decode(raw))
            expected=wire.output(kind,direct.SOLVE[kind](data,qs))
            yield dict(set="stress", number=24+6*confirm.FAMILY.index(kind)+idx,
                       kind=kind, app=code, n=len(data),q=len(qs),target=idx,
                       input=confirm.digest(raw),answer=confirm.digest(expected)),raw,expected


def schedule(turn):
    jobs=list(range(48))
    random.Random(711961).shuffle(jobs)
    return jobs if turn==1 else jobs[::-1]


def sequence(number,turn):
    return "".join(confirm.order(1000+number, r, turn) for r in range(5))


def run(args):
    known=json.loads((HERE/"measurements/one.jsonl").read_bytes().splitlines()[0])
    assert confirm.digest(args.clock.read_bytes())==known["clock"]
    assert confirm.digest(args.binary.read_bytes())==known["binary"]
    cases = {info["number"]:(info,raw,expected) for info,raw,expected in full_inputs()}
    assert sorted(cases)==list(range(48))
    turn=args.turn
    meta=dict(turn=turn,python=platform.python_version(),revision=pages.REVISION,
              clock=known["clock"],binary=known["binary"])
    with args.dest.open("x",encoding="ascii") as out, tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(meta),file=out,flush=True)
        path=Path(tmp)/"job.sb"
        answer=Path(tmp)/"expected"
        for index,code in enumerate(schedule(turn)):
            job,raw,expected=cases[code]
            path.write_bytes(raw)
            answer.write_bytes(expected)
            order=sequence(code,turn)
            run=subprocess.run([args.clock.resolve(),args.binary.resolve(),path,answer,sys.executable,
                                HERE/"run.py",confirm.FIXED[job["kind"]],order],
                               check=True,capture_output=True,timeout=300)
            replies=[s.split() for s in run.stdout.decode("ascii").splitlines()]
            assert len(replies)==45 and all(row[0]==tag and row[2]=="1" and int(row[1])>0
                                             for tag,row in zip(order,replies))
            rec=dict(job=job,order=order,ns=[int(row[1]) for row in replies])
            print(json.dumps(rec,separators=(",",":")),file=out,flush=True)
            print(index+1,job["set"],job["kind"],job["app"],flush=True)


def load(turn, jobs=None):
    primary=json.loads((HERE/"measurements/one.jsonl").read_bytes().splitlines()[0])
    lines=(HERE/f"measurements/extra-{turn}.jsonl").read_text().splitlines()
    meta=json.loads(lines[0])
    assert all(meta[k]==primary[k] for k in ("clock","binary"))
    assert meta["revision"]==pages.REVISION and meta["turn"]==turn and len(lines)==49
    result=[]
    for i,line in zip(schedule(turn),lines[1:]):
        r=json.loads(line)
        assert r["job"]["number"]==i
        if jobs is not None:
            assert r["job"]==jobs[i]
        assert r["order"]==sequence(i,turn)
        assert len(r["ns"])==45 and all(type(t) is int and t>0 for t in r["ns"])
        r["times"]=confirm.row_medians(r)
        result.append(r)
    return sorted(result,key=lambda r:r["job"]["number"])


def report(check_inputs):
    jobs={a["number"]:a for a,_,_ in full_inputs()} if check_inputs else None
    x,y=load(1,jobs),load(2,jobs)
    assert all(a["job"]==b["job"] for a,b in zip(x,y))
    lines=["# Transfer to document queries and stress cases", "",
           "The [original program](DECISION.md) was already frozen. Both passes ran the same "
           "executable and the same per-family Python controls. We changed the application inputs. "
           "There were 48 jobs, five fresh processes for each of nine methods and two passes in "
           "opposite order, for 4,320 launches. Every child’s output was checked byte for byte.", "",
           "[Pass one](measurements/extra-1.jsonl) · [Pass two](measurements/extra-2.jsonl) · "
           "[Run or verify](external.py)", "",
           "## Public documentation", "",
           f"The [extractor](corpus/pages.py) reads 3,439 Markdown files at [revision {pages.REVISION[:8]}]"
           f"(https://github.com/hugolikesC/speedups/tree/{pages.REVISION}). They contain 17,260,956 bytes. "
           "The directed graph has 3,952 distinct source and destination pairs from simple relative Markdown "
           "links. Its parser skips links with spaces and has no general Markdown grammar. The data are real. "
           "The questions were designed for this study and are not a trace of reader activity. "
           "Reading the repository and preparing the batch are outside the timed command. "
           "Each job link explains the construction and any clipping.", "",
           "## Independent stress examples", "",
           "Each review examines one of the explicit compiled algorithms. A Python generator creates "
           "one example at size parameter 4,096 intended to expose a weak case. The review reflects "
           "inspection before launch. Timing a stress case can contradict its prediction. "
           "Do not infer workload frequencies from these examples.", "",
           "## Whole-process comparisons", "",
           "Each ratio divides the sum of the rival's per-job medians by the sum for A. "
           "P scans in Python, F uses the fixed developed Python method, 0 is the direct compiled method. "
           "The best fixed rival stays constant within one row. The last two columns compare A with "
           "each job’s fastest competing median. Ties are separate from wins.", "",
           "| Pass | Set | Jobs | P/A | F/A | 0/A | Best fixed/A | Best per job/A | A wins | A ties |",
           "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for i,rs in enumerate((x,y),1):
        for group in ("corpus","stress"):
            data=audit.selection(rs,set=group)
            assert len(data)==24
            t=audit.stats(data)
            lines.append(f'| {i} | {group} | 24 | '+ "".join(f'{t["rel"][m]:.3f}× | ' for m in "PF0")
                         +f'{audit.headline(t)} | {t["oracle"]:.3f}× | {t["wins"]} | {t["ties"]} |')
    for i,rs in enumerate((x,y),1):
        lines+=["",f"## Individual medians in pass {i}", "",
                "Times are milliseconds. The target column names the reviewed algorithm for a stress job. "
                "The ratio uses the fastest rival on that job. See the [method key](native/README.md).", "",
                "| Set | Family | Job | Target | N | Q | " + " | ".join(confirm.MODES)+" | Best | Ratio |",
                "| --- | --- | --- | --- | ---: | ---: |"+" ---: |"*11]
        for r in rs:
            j,t=r["job"],r["times"]
            kind,k=j["kind"],j["app"]
            if j["set"]=="corpus":
                link=f"corpus/{kind}/{k}/README.md"
                target="—"
            else:
                link=f"reviews/{kind}/{k}/REVIEW.md"
                target=NATIVE[kind][j["target"]]
            lines.append(f'| {j["set"]} | {kind} | [{k}]({link}) | {target} | {j["n"]} | {j["q"]} | '
                        + "".join(f"{t[k]/1e6:.3f} | " for k in confirm.MODES)
                        + f" {audit.best(t)} | {audit.ratio(t):.3f}× |")
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    cmd=sub.add_parser("run")
    cmd.add_argument("turn",type=int,choices=(1,2))
    for arg in ("binary","clock","dest"):
        cmd.add_argument(arg,type=Path)
    for action in ("verify","report"):
        sub.add_parser(action).add_argument("--inputs",action="store_true")
    opts=p.parse_args()
    if opts.action=="run":
        run(opts)
    elif opts.action=="report":
        print(report(opts.inputs),end="")
    else:
        assert (HERE/"TRANSFER.md").read_bytes()==report(opts.inputs).encode()
        print("Verified 4,320 further launches.")
