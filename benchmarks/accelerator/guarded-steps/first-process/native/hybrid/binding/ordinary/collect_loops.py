"""A fresh process for each first result from an ordinary integer loop."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from py_compile import compile as write_bytecode, PycInvalidationMode
from random import Random
from shutil import copyfile
from subprocess import run, PIPE
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import measure as binding

NAMES = tuple("g"+str(i) for i in range(1, 13))
SIZES = (8, 1_000_000)
METHODS = ("plain", "expert", "source", "installed")
FILES = ("instant_loop.py", "test.py", "collect_loops.py", "request.py", "PLAN.md")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def pins(root, names):
    hashes = {k: digest(root/k) for k in names}
    return hashes, "".join(f"{v}  {k}\n" for k, v in hashes.items())


def inputs():
    code, frozen = pins(HERE, FILES)
    cases, extra = pins(HERE/"applications", (k+".py" for k in NAMES))
    assert frozen.encode("ascii") == (HERE/"candidate.sha256").read_bytes()
    assert extra.encode("ascii") == (HERE/"applications.sha256").read_bytes()
    return dict(code=code, cases=cases, binding=binding.sources())


def schedule(t):
    rng = Random(6600271)
    jobs = []
    for index, k in enumerate(NAMES):
        for n in SIZES:
            order = []
            for _ in range(3):
                turn = list(METHODS)
                rng.shuffle(turn)
                order.extend(turn)
            seed = (16_480_271, 75_024_371)[t-1] + index
            jobs.append((k, n, seed, order if t == 1 else order[::-1]))
    rng.shuffle(jobs)
    return jobs if t == 1 else jobs[::-1]


def path(k):
    return HERE/"applications"/(k+".py")


def result(value):
    if type(value) is int:
        assert -(1 << 63) <= value < (1 << 63)
        return value
    assert type(value) is tuple and 1 <= len(value) <= 16
    assert all(type(n) is int and -(1 << 63) <= n < (1 << 63) for n in value)
    return value


def reference(k, n, seed):
    file = path(k)
    env = {"__name__": "isolated", "__file__": str(file)}
    exec(compile(file.read_bytes(), str(file), "exec"), env)
    value = result(env["solve"](seed, n))
    assert value == result(env["control"](seed, n)), (k, n, seed)
    return value


def prepare(tmp):
    for method in METHODS[2:]:
        target = tmp/method
        target.mkdir()
        file = target/"instant_loop.py"
        copyfile(HERE/file.name, file)
        assert digest(file) == digest(HERE/file.name)
        if method == "installed":
            output = write_bytecode(str(file), dfile=file.name, doraise=True,
                                    invalidation_mode=PycInvalidationMode.CHECKED_HASH)
    assert not (tmp/"source"/"__pycache__").exists()
    return digest(Path(output))


def observation(tmp, engine, name, n, seed, method, answer):
    command = [sys.executable, "-IBS", "-bb", str(HERE/"request.py"), str(path(name)),
               method, str(tmp/method), str(engine), str(seed), str(n)]
    begin = perf_counter_ns()
    child = run(command, stdout=PIPE, stderr=PIPE)
    outer = perf_counter_ns() - begin
    if child.returncode or child.stderr:
        raise RuntimeError((name, method, child.returncode, child.stderr))
    line, sep, value = child.stdout.partition(b"\n")
    assert sep and value == (repr(answer)+"\n").encode("ascii"), (name, method, value, answer)
    setup, call = map(int, line.split())
    assert (setup == 0 if method in METHODS[:2] else setup > 0)
    assert call > 0 and setup + call <= outer
    return [outer, setup, call]


def collect(t, engine, destination):
    info = inputs()
    sys.path[:0] = [str(HERE), str(engine)]
    import instant_loop as api
    import stepfast_native
    assert Path(api.__file__).resolve() == HERE/"instant_loop.py"
    assert Path(stepfast_native.__file__).resolve().parent == engine
    library = "libstepfast." + ("dylib" if sys.platform == "darwin" else "so")
    binaries, _ = pins(engine, (library, "stepfast_native.abi3.so"))
    destination.mkdir(exist_ok=True, parents=True)
    output = destination/f"pass-{t}.jsonl"
    with TemporaryDirectory() as temporary, output.open("x", encoding="ascii") as stream:
        def save(row):
            print(json.dumps(row, separators=(",", ":")), file=stream, flush=True)
        tmp = Path(temporary)
        binaries["bytecode"] = prepare(tmp)
        save(dict(turn=t, python=platform.python_version(), system=platform.system(),
                  os=platform.mac_ver()[0] or platform.release(), cpu=platform.machine(),
                  binaries=binaries, sources=info))
        for i, (k, n, seed, order) in enumerate(schedule(t), 1):
            answer = reference(k, n, seed)
            report = api.report(path(k).read_bytes(), "solve", seed, n)
            assert result(report.pop("value")) == answer
            timings = [observation(tmp, engine, k, n, seed, method, answer) for method in order]
            save([k, n, seed, answer, report, order, timings])
            print(t, i, k, n, flush=True)
        assert not (tmp/"source"/"__pycache__").exists()
    return output


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("turn", type=int, choices=(1, 2))
    cli.add_argument("engine", type=Path)
    cli.add_argument("directory", type=Path)
    opts = cli.parse_args()
    print(collect(opts.turn, opts.engine.resolve(), opts.directory.resolve()))
