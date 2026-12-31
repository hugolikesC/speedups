"""Check recorded command timings, replay the selection and render the results."""
from argparse import ArgumentParser
import json
from math import prod
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import declines
from declines import screen,launch,cases

M=HERE/"measurements"
GROUPS=("reserved","short","middle","large","documents","control")


def read(turn,inputs=False):
    lines=(M/f"commands-{turn}.jsonl").read_bytes().splitlines()
    assert len(lines)==101
    meta=json.loads(lines[0])
    assert meta["turn"]==turn and meta["revision"]==cases.confirm.REVISION
    assert meta["snapshot"]==cases.transfer.SOURCE and meta["version"]==cases.confirm.VERSION
    assert meta["arch"]=="arm64" and meta["system"]=="Darwin"
    assert meta["python"].startswith("3.13." if turn==1 else "3.15.")
    assert set(meta["modules"])=={"__init__","accelerator","_groups","sum_query","_moments"}
    assert set(meta["files"])=={"primary","compare"}
    assert meta["fingerprint"]==cases.confirm.seal(HERE/"new")==(HERE/"RESERVED.txt").read_text().strip()
    for p in ("modules","files"):
        assert all(len(bytes.fromhex(x))==32 for x in meta[p].values())
    specs=list(launch.specs())
    tables=cases.transfer.prepare() if inputs else None
    work={}
    for i,line in zip(launch.order(turn),lines[1:]):
        r=json.loads(line)
        j=r["job"]
        assert i==j["id"] and i not in work
        spec=specs[i]
        assert tuple(j[n] for n in ("folder","name","scale","seed"))==spec
        assert all(type(t) is int and 0<=t<=16384 for t in j["rows"])
        assert j["choices"]==prod(j["rows"]) and 0<j["length"]<=8*1024*1024
        if spec[0]=="new":
            assert j["n"]==launch.LENGTHS[len(j["rows"])][launch.SIZES.index(spec[2])]
        elif spec[0]=="corpus":
            assert len(j["rows"])==2 and j["n"]==0
        else:
            assert j["rows"]==[int(spec[2])]*4
        assert all(len(bytes.fromhex(j[k]))==32 for k in ("data","text","result"))
        assert r["sequence"]==launch.sequence(i,spec,turn)
        assert len(r["sequence"])==len(r["ns"])==5*len(launch.methods(spec))
        assert all(type(v) is int and v>0 for v in r["ns"])
        r["t"]={k:median(t for code,t in zip(r["sequence"],r["ns"]) if code==k)
                for k in launch.methods(spec)}
        if inputs:
            assert launch.inputs(i,spec,tables)[0]==j,i
        work[i]=r
    assert sum(len(r["ns"]) for r in work.values())==2140
    return meta,[work[i] for i in range(100)]


def data(inputs=False):
    a,x=read(1,inputs)
    b,y=read(2)
    assert a["modules"]==b["modules"] and a["files"]==b["files"]
    assert launch.order(1)==launch.order(2)[::-1]
    for one,two in zip(x,y):
        assert one["job"]==two["job"] and one["sequence"]==two["sequence"][::-1]
    choices=screen.selection(screen.read(screen.DEVELOPMENT,inputs)[1])
    skipped=declines.read(M/"declines.jsonl",inputs)
    return (a,b),(x,y),choices,skipped


def choose(rows,group):
    if group in ("reserved","control"):
        folder="new" if group=="reserved" else group
        return [r for r in rows if r["job"]["folder"]==folder]
    return [r for r in rows if r["job"]["scale"]==group]


def stats(rows,k):
    times=[r["t"] for r in rows if k in r["t"]]
    ratios=[t[k]/t["A"] for t in times]
    wins=sum(x>1 for x in ratios)
    ties=ratios.count(1)
    a=sum(x["A"] for x in times)
    b=sum(x[k] for x in times)
    return b/a,wins,ties,len(times)-wins-ties,min(ratios),max(ratios),a,b


def passed(rows,k):
    rel,_,_,_,low,*_=stats(rows,k)
    return rel>=2 and low>=10/11


def report(inputs=False):
    meta,both,choice,skips=data(inputs)
    main=choice["exact"]
    checked=choice["checked"]
    base=main if checked else choice["runner"]
    def ratio(g,k):
        return " and ".join(f"{stats(choose(rows,g),k)[0]:.3f}×" for rows in both)
    def wins(g,k):
        return " and ".join(str(stats(choose(rows,g),k)[1]) for rows in both)
    def verdict(g,k):
        return "passed" if all(passed(choose(rows,g),k) for rows in both) else "missed"
    desc=f"first tries {checked} and falls back to {main}" if checked else f"uses {main} directly"
    text=["# One exact table query from launch to process exit", "",
        "[Plan](DESIGN.md) · [Selection](SCREEN.md) · [Verification](audit.py) · "
        "[Pass one](measurements/commands-1.jsonl) · [Pass two](measurements/commands-2.jsonl) · "
        "[Refusals](measurements/declines.jsonl)", "",
        f'On 72 reserved jobs the installed Python solver took {ratio("reserved","P")} '
        f'the time of the selected Go command in total. The latter finished first on '
        f'{wins("reserved","P")} jobs. Direct Python loops took {ratio("reserved","D")} as long, '
        f'while the other general Go path took {ratio("reserved","B")} as long.', "",
        f'For the large reserved jobs the direct loops took {ratio("large","D")} the time of the '
        f'command. On the 24 familiar document queries the ratios were {ratio("documents","D")}. '
        f'The compiled document specialists took {ratio("documents","X")} as long. The separate '
        'four-table control was also used for selection. Neither transfer group is held out.', "",
        f'A {desc}. B uses {base} with the same general reader. P uses the portable '
        f'[0.24.0 Python release](https://github.com/hugolikesC/speedups/releases/tag/v0.24.0). '
        'D runs literal Python code written for the question. X uses a compiled formula for a '
        'known question. Like D, X need not parse a formula. B and X share a control binary. '
        'Comparisons across languages include the cost of the runtime, input format and implementation.', "",
        f'All 4,280 processes returned the expected integer. The Python controls used CPython '
        f'{meta[0]["python"]} and {meta[1]["python"]}. Both passes used the same compiled executables '
        'on one Apple Silicon Mac. Each median uses five interleaved launches. The second pass reverses '
        'both orders. The clock includes process startup, reading the prepared data, calculation, '
        'output capture and exit. Compilation, installation, preparation and verification are separate. '
        'The operating system may retain files and bytecode between invocations.', "",
        "## Sums of medians", "",
        "Each ratio is the sum of the rival’s job medians divided by that for A. Above one favors A. "
        "The last two columns give the least and greatest ratio among individual jobs.", "",
        "| Pass | Group | Jobs | Rival | A ms | Rival ms | Ratio | A wins | Ties | Losses | Low | High |",
        "| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for turn,rows in enumerate(both,1):
        for g in GROUPS:
            jobs=choose(rows,g)
            assert len(jobs)==(72 if g=="reserved" else 4 if g=="control" else 24)
            for k in "PDBX":
                if k not in jobs[0]["t"]:
                    continue
                r,w,t,l,lo,hi,a,b=stats(jobs,k)
                text.append(f"| {turn} | {g} | {len(jobs)} | {k} | {a/1e6:.2f} | {b/1e6:.2f} | "
                            f"{r:.3f}× | {w} | {t} | {l} | {lo:.3f}× | {hi:.3f}× |")
    text.extend(["","## Predefined targets","",
        "A consistent gain needs a ratio of at least two in every relevant group in each pass, "
        "with no job individually more than 10% slower.", ""])
    for k in "PDB":
        tests=[verdict(g,k) for g in launch.SIZES]
        overall="passed" if all(v=="passed" for v in tests) else "missed"
        text.append(f"* Against {k}, A {overall} the overall rule. The short, middle and large groups "
                    f"{tests[0]}, {tests[1]} and {tests[2]} their separate tests.")
    text.append(f'* Against X, A {verdict("documents","X")} on documents and '
                f'{verdict("control","X")} on the four independent tables.')
    text.extend(["","## Fixed-width refusals in the 100 jobs","",
        "One extra correctness run outside the clock used all 24 engines for every job. "
        "The measurements above use actual combined commands including any fallback. "
        "The first three columns partition the 72 reserved jobs.", "",
        "| Method | Short | Middle | Large | Documents | Four lists |",
        "| --- | ---: | ---: | ---: | ---: | ---: |"])
    for k in cases.TRY:
        ns=[sum(k in skips[r["job"]["id"]]["declined"] for r in choose(both[0],g)) for g in GROUPS[1:]]
        text.append(f"| {k} | "+" | ".join(map(str,ns))+" |")
    text.extend(["","## Executable fingerprints","",
        f'* A used SHA-256 `{meta[0]["files"]["primary"]}`.',
        f'* B and X used SHA-256 `{meta[0]["files"]["compare"]}`.'])
    for turn,rows in enumerate(both,1):
        text.extend(["",f"## Pass {turn} medians in milliseconds","",
            "Positions counts possible tuples before any filters. It does not count operations executed by A.", "",
            "| Set | Task | Size | Rows | Positions | A | P | D | B | X |",
            "| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for r in rows:
            j=r["job"]
            folder,name=j["folder"],j["name"]
            sizes=" × ".join(map(str,j["rows"]))
            link=(f"new/{name}/README.md" if folder=="new" else
                  f"../sum-query/corpus/{name}/README.md" if folder=="corpus" else "../sum-query/control.py")
            times=[f'{r["t"][k]/1e6:.3f}' if k in r["t"] else "—" for k in "APDBX"]
            text.append(f'| {folder} | [{name}]({link}) | {j["scale"]} | {sizes} | {j["choices"]:,} | '
                        +" | ".join(times)+" |")
    return "\n".join(text)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("report","verify"))
    p.add_argument("--inputs",action="store_true")
    opts=p.parse_args()
    result=report(opts.inputs)
    if opts.mode=="verify":
        assert (HERE/"SCREEN.md").read_bytes()==screen.report(screen.DEVELOPMENT).encode()
        assert (HERE/"RESULTS.md").read_bytes()==result.encode()
        print("Verified native selection and 4,280 commands")
    else:
        print(result,end="")
