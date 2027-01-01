"""Two fresh interpreters for every pair of one-shot command launches."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from time import perf_counter_ns
import json
import os
import platform
import subprocess
import sys
import sysconfig

HERE=Path(__file__).resolve().parent
GUARDED=HERE.parent/"guarded-steps"
FIRST=GUARDED/"firststep"
PATCH=FIRST/"patchwork"
PROGRAMS=[FIRST/"marks.py",PATCH/"reading.py",
          GUARDED/"first-process/native/hybrid/distribution/position.py",
          GUARDED/"first-process/native/hybrid/binding/ordinary/command/fees.py"]
SOURCES=[HERE/f for f in ("build.py","launch.c","check.py","request.py","study.py","PLAN.md")]+PROGRAMS
METHODS=("standard","native")


def digest(data):
    return sha256(data).hexdigest()


def pins():
    return [digest(p.read_bytes()) for p in SOURCES]


def encode(row):
    return json.dumps(row,separators=(",",":"))


def inputs(turn):
    rows=(384,3072)[turn-1]
    lines=[f"g{(i*23+turn)%31:02d}\t{(i*i+3*turn)%10007:05d}\titem-{i:04d}\n" for i in range(rows)]
    size=(200000,1000000)[turn-1]
    data={"records.tsv":"".join(lines).encode("ascii"),
          "sorted.tsv":"".join(sorted(lines)).encode("ascii"),
          "levels.bin":bytes([1])*(size//2)+bytes([7])+bytes([turn+1])*(size-size//2-1)}
    return data


def panel(turn,python="python",engine="engine"):
    text="records.tsv"
    size=("200000","1000000")[turn-1]
    marks,reading,position,fees=map(str,PROGRAMS)
    cases={
        "exit":["/usr/bin/true"],
        "nonzero":["/usr/bin/false"],
        "echo":["/bin/echo","a literal * with space"],
        "format":["/usr/bin/printf","%s\\n","ready"],
        "name":["/usr/bin/basename","one/two/readings.csv",".csv"],
        "directory":["/usr/bin/dirname","one/two/readings.csv"],
        "copy":["/bin/cat",text],
        "count":["/usr/bin/wc","-l",text],
        "head":["/usr/bin/head","-n","15",text],
        "tail":["/usr/bin/tail","-n","23",text],
        "columns":["/usr/bin/cut","-f","1,3",text],
        "filter":["/usr/bin/grep","-c","^g03",text],
        "sort":["/usr/bin/sort",text],
        "sum":["/usr/bin/awk","{s+=$2}END{print s}",text],
        "substitute":["/usr/bin/sed","s/item-/sample /",text],
        "compare":["/usr/bin/cmp","sorted.tsv",text],
        "py-output":[python,"-IBS","-c","print(sum(range(1500)))"],
        "py-count":[python,"-IBS","-c","print(len(open('records.tsv','rb').readlines()))"],
        "py-binary":[python,"-IBS","-c","import sys;sys.stdout.buffer.write(bytes(range(256))*64)"],
        "py-error":[python,"-IBS","-c","import sys;print('diagnostic',file=sys.stderr);sys.exit(3)"],
        "fs-range":[engine,"range",fees,"fee",size,"7"],
        "fs-step":[engine,"step",position,"1",size],
        "fs-changes":[engine,"bytes",reading,"reading","levels.bin","0"],
        "fs-marks":[engine,"bytes",marks,"records",text,"103"],
    }
    assert len(cases)==24
    return cases


def schedule(turn):
    rng=Random(982177)
    cases=list(panel(turn))
    rng.shuffle(cases)
    jobs=[]
    for name in cases:
        methods=[]
        for _ in range(5):
            pair=list(METHODS)
            rng.shuffle(pair)
            methods+=pair
        jobs.append((name,methods if turn==1 else methods[::-1]))
    return jobs if turn==1 else jobs[::-1]


def expected_engine(turn):
    with (PATCH/f"measurements/pass-{turn}.jsonl").open(encoding="ascii") as file:
        return json.loads(next(file))["binaries"]["combined"]


def invoke(argv,root):
    return subprocess.run(argv,stdin=subprocess.DEVNULL,capture_output=True,cwd=root)


def observe(folder,method,command,root,reference):
    argv=[sys.executable,"-IBS","-bb",str(HERE/"request.py"),str(folder),method,*command]
    start=perf_counter_ns()
    result=invoke(argv,root)
    wall=perf_counter_ns()-start
    assert result.returncode==0 and not result.stderr,(method,result.stderr)
    line,sep,raw=result.stdout.partition(b"\n")
    setup,call,status,n,m=map(int,line.split())
    assert sep and len(raw)==n+m and n>=0 and m>=0 and min(setup,call)>0 and setup+call<=wall
    assert (status,raw[:n],raw[n:])==(reference.returncode,reference.stdout,reference.stderr)
    return [wall,setup,call]


def collect(folder,engine,dest,turn):
    env=platform.python_version()
    key="py%d%d"%sys.version_info[:2]
    extension=folder/("direct_launch"+sysconfig.get_config_var("EXT_SUFFIX"))
    assert platform.system()=="Darwin" and platform.machine()=="arm64"
    exe_hash=digest(engine.read_bytes())
    assert exe_hash==expected_engine(turn)
    files=inputs(turn)
    panel_full=panel(turn,sys.executable,str(engine))
    tools={k:digest(Path(args[0]).read_bytes()) for k,args in panel_full.items()}
    dest.mkdir(parents=True,exist_ok=True)
    path=dest/f"{key}-{turn}.jsonl"
    with TemporaryDirectory() as temporary,path.open("x",encoding="ascii") as log:
        root=Path(temporary)
        for name,data in files.items():
            (root/name).write_bytes(data)

        def save(row):
            print(encode(row),file=log,flush=True)

        save(dict(turn=turn,python=env,os=platform.mac_ver()[0],cpu=platform.machine(),
                  extension=digest(extension.read_bytes()),size=extension.stat().st_size,
                  sources=pins(),inputs=[digest(x) for x in files.values()],tools=tools))
        for i,(name,order) in enumerate(schedule(turn),1):
            cmd=panel_full[name]
            reference=invoke(cmd,root)
            expected={"nonzero":1,"compare":1,"py-error":3}.get(name,0)
            assert reference.returncode==expected,(name,reference.returncode,reference.stderr)
            streams=[[len(x),digest(x)] for x in (reference.stdout,reference.stderr)]
            timings=[observe(folder,method,cmd,root,reference) for method in order]
            save([name,expected,streams,order,timings])
            print(key,turn,i,name,flush=True)
    return path


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    cli=ArgumentParser(description=__doc__)
    for label in ("folder","engine","destination"):
        cli.add_argument(label,type=Path)
    cli.add_argument("turn",type=int,choices=(1,2))
    args=cli.parse_args()
    assert os.environ.get("LC_ALL")=="C"
    print(collect(args.folder.resolve(),args.engine.resolve(),args.destination.resolve(),args.turn))
