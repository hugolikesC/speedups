"""Check recorded command timings, replay the selection and render the results."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import probes
from probes import screen,launch,cases

M=HERE/"measurements"
GROUPS=("new","applications")
LABELS={"new":"Reserved","applications":"Familiar"}
SCALES=dict(zip(launch.SIZES,("Short","Middle","Large","Trillion")))



def read(turn,inputs=False):
    lines=(M/f"commands-{turn}.jsonl").read_bytes().splitlines()
    assert len(lines)==193
    meta=json.loads(lines[0])
    assert meta["turn"]==turn and meta["revision"]==launch.REVISION
    assert meta["version"]==launch.VERSION
    assert meta["arch"]=="arm64" and meta["system"]=="Darwin"
    assert meta["python"].startswith("3.13." if turn==1 else "3.15.")
    assert set(meta["modules"])=={"__init__","accelerator","range_sum","_power_sums","_range_check"}
    assert set(meta["files"])=={"primary","compare"}
    assert meta["fingerprint"]==launch.manifest()==(HERE/"RESERVED.txt").read_text().strip()
    for p in ("modules","files"):
        assert all(len(bytes.fromhex(x))==32 for x in meta[p].values())
    specs=list(launch.specs())
    work={}
    for i,line in zip(launch.order(turn),lines[1:]):
        r=json.loads(line)
        j=r["job"]
        assert i==j["id"] and i not in work
        spec=specs[i]
        assert tuple(j[n] for n in ("folder","name","scale","seed"))==spec
        assert 1<=j["fields"]<=5 and 0<j["length"]<=65536
        assert type(j["points"]) is int and j["points"]>=0
        if spec[2] in ("short","long"):
            assert j["n"]==(4 if spec[2]=="short" else 10**12)
        else:
            assert j["points"]>=cases.original.TARGETS[spec[2]]
        if spec[0]=="new":
            assert j["fields"] in (3,4)
        assert all(len(bytes.fromhex(j[k]))==32 for k in ("data","text","result"))
        assert r["sequence"]==launch.sequence(i,spec,turn)
        assert len(r["sequence"])==len(r["ns"])==5*len(launch.methods(spec))
        assert all(type(v) is int and v>0 for v in r["ns"])
        r["t"]={k:median(t for code,t in zip(r["sequence"],r["ns"]) if code==k)
                for k in launch.methods(spec)}
        if inputs:
            assert launch.inputs(i,spec)[0]==j,i
        work[i]=r
    assert sum(len(r["ns"]) for r in work.values())==4080
    return meta,[work[i] for i in range(192)]


def data(inputs=False):
    a,x=read(1,inputs)
    b,y=read(2)
    assert a["modules"]==b["modules"] and a["files"]==b["files"]
    assert launch.order(1)==launch.order(2)[::-1]
    for one,two in zip(x,y):
        assert one["job"]==two["job"] and one["sequence"]==two["sequence"][::-1]
    choices=screen.selection(screen.read(screen.DEVELOPMENT,inputs)[1])
    skipped=probes.read(M/"probes.jsonl",inputs)
    return (a,b),(x,y),choices,skipped


def choose(rows,group,scale=None):
    return [r for r in rows if r["job"]["folder"]==group and (not scale or r["job"]["scale"]==scale)]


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
    meta,both,choice,checks=data(inputs)
    main=choice["exact"]
    checked=choice.get("checked")
    base=main if checked else choice["runner"]
    def ratio(g,k):
        return " and ".join(f"{stats(choose(rows,'new',g),k)[0]:.3f}×" for rows in both)
    def wins(g,k):
        return " and ".join(str(stats(choose(rows,'new',g),k)[1]) for rows in both)
    desc=f"first tries {checked} and falls back to {main}" if checked else f"uses {main} directly"
    text=["# Nested sums from launch to exit", "",
        "[Plan](DESIGN.md) · [Selection](SCREEN.md) · [Verification](audit.py) · "
        "[Pass one](measurements/commands-1.jsonl) · [Pass two](measurements/commands-2.jsonl) · "
        "[Cross-checks](measurements/probes.jsonl)", "",
        f'On 96 reserved jobs the installed Python solver took {ratio(None,"P")} '
        f'the time of the selected Go command in total. The command finished sooner on {wins(None,"P")} jobs. '
        f'On the short tests the direct Python loop took {ratio("short","D")} as long. '
        f'On the large tests the direct loop took {ratio("large","D")} as long.',"",
        f'A {desc}. The general Go control B uses {base} and took {ratio(None,"B")} as long '
        'on the full reserved group. X is a different compiled shortcut written for each familiar example. '
        'It shares a test binary with B. P runs the portable '
        f'[{meta[0]["version"]} package](https://github.com/hugolikesC/speedups/releases/tag/v{meta[0]["version"]}). '
        'D applies a literal Python loop written for the problem. It is omitted at the largest horizon.',"",
        "Short means an outer stop of four. Middle and large reach at least 25,000 and 2.5 million terms. Trillion means an outer stop of 10¹². "
        "Both general commands parse the formula and parameters. D and X already know the formula and only read parameters. "
        "The number of requested terms gives no measured speed for a loop we did not run.","",
        f'All 8,160 launches returned the expected result. The passes used CPython {meta[0]["python"]} and '
        f'{meta[1]["python"]} on one Apple Silicon Mac with the same native executables. Each job ran '
        'in five shuffled blocks. The second pass reversed both orders. Times include launching a new '
        'process, loading prepared data, computing, capturing output and exiting. Installation, builds, '
        'preparing the files and result checks are outside the timer. The operating system may cache files. '
        'Cross-language comparisons include interpreter startup and other implementation differences.',""]
    if checked:
        count=sum(checked in r["declined"] for r in checks)
        text.extend([f"On {count} of the 192 inputs the first method declined during the independent check. "
                     "The timed release command pays for both attempts whenever this happens.",""])
    text.extend(["## Ratios by size","",
        "A ratio greater than one favors A. Divide the sum of the rival’s job medians by the sum for A on "
        "the same inputs. Low and high give the extreme individual ratios. Each scale has 24 inputs.", "",
        "| Pass | Set | Size | Rival | A ms | Rival ms | Ratio | Wins | Ties | Losses | Low | High |",
        "| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for turn,rows in enumerate(both,1):
        for group in GROUPS:
            for scale,title in SCALES.items():
                g=choose(rows,group,scale)
                assert len(g)==24
                for k in "PDBX":
                    if k not in g[0]["t"]:
                        continue
                    ratio1,w,t,l,low,high,a,b=stats(g,k)
                    text.append(f"| {turn} | {LABELS[group]} | {title} | {k} | {a/1e6:.3f} | {b/1e6:.3f} | "
                                f"{ratio1:.3f}× | {w} | {t} | {l} | {low:.3f}× | {high:.3f}× |")
    text.extend(["","## Twofold target","",
        "Require a ratio of at least two and no loss greater than 10% on either pass. The same rule applies to each rival.", "",
        "| Set | Size | P | D | B | X |","| --- | ---: | --- | --- | --- | --- |"])
    for group in GROUPS:
        for scale,title in SCALES.items():
            parts=[choose(rows,group,scale) for rows in both]
            results=[]
            for k in "PDBX":
                if k not in parts[0][0]["t"]:
                    results.append("—")
                else:
                    results.append("Yes" if all(passed(g,k) for g in parts) else "No")
            text.append(f"| {LABELS[group]} | {title} | "+" | ".join(results)+" |")
    text.extend(["","## Executable fingerprints","",
        f'* A used SHA-256 `{meta[0]["files"]["primary"]}`.',
        f'* B and X used SHA-256 `{meta[0]["files"]["compare"]}`.'])
    for turn,rows in enumerate(both,1):
        text.extend(["",f"## Pass {turn} medians in milliseconds","",
            "| Set | Task | Size | Outer stop | Terms | A | P | D | B | X |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for r in rows:
            j=r["job"]
            folder,name=j["folder"],j["name"]
            link=(f"new/{name}/README.md" if folder=="new" else f"../range-sums/loop/{name}/README.md")
            times=[f'{r["t"][k]/1e6:.3f}' if k in r["t"] else "—" for k in "APDBX"]
            text.append(f'| {LABELS[folder]} | [{name}]({link}) | {SCALES[j["scale"]]} | '
                        f'{j["n"]:,} | {j["points"]:,} | '+" | ".join(times)+" |")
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
        print("Verified native selection and 8,160 commands")
    else:
        print(result,end="")
