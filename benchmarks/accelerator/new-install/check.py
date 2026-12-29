"""Offline synthetic checks. Never invoke venv, pip, a wheel or a study clock."""
from collections import Counter
from copy import deepcopy
import io
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unicodedata import normalize
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver
import protocol as p
from protocol import need
import tables
import worker


def reject(fn):
    try:
        fn()
    except (ValueError, FileExistsError):
        return
    raise AssertionError("invalid fixture accepted")


def fixture():
    jobs = p.register()
    package = {f"speedups/{name}": p.stamp(name) for name in ("__init__.py", "first.py", "fused.c")}
    artifacts = {}
    for py in p.BUILDS:
        artifacts[py] = dict(filename=f"speedups_lab-0.21.0-cp{py}-cp{py}-macosx_11_0_arm64.whl",
                             version="0.21.0", sha256=p.stamp(py),
                             extension=f"speedups/_fused.cpython-{py}-darwin.so",
                             extension_sha256=p.stamp(["fake", py]))
    return p.manifest("a"*40, package, artifacts, jobs)


def design(pin):
    jobs = pin["jobs"]
    worker.normalize = normalize
    for n, shape in p.CASES:
        cases = [j for j in jobs if (j["n"], j["shape"]) == (n, shape)]
        need([j["seed"] for j in cases] == list(p.SEEDS), "seed grid")
        pairs = Counter()
        for py in p.BUILDS:
            orders = [j["orders"][py] for j in cases]
            need(all(set(col) == set(p.METHODS) for col in zip(*orders)), "arm balance")
            for order in orders:
                pairs.update(zip(order, order[1:]))
        need(len(pairs) == 20 and set(pairs.values()) == {2}, "order balance")
        job = cases[0]
        data, expected = p.material(job)
        items = tuple(data.decode("utf8").splitlines())
        keys = tuple(map(worker.prepare, items))
        need(len(set(items)) == len(items) == n and len(set(keys)) == job["k"], "cardinality")
        answer = tuple(map(worker.finish, keys))
        need(worker.keys(items) == answer and p.digest(repr(answer).encode()) == expected
             and job["input"] == p.digest(data), "catalogue answer")


def observation(job, method, launch):
    modules = []
    if method in ("Portable", "Bundled"):
        modules.extend(("speedups", "speedups.first"))
    if method == "Bundled":
        modules.append("speedups._fused")
    imports = 1000 if modules else 0
    return dict(method=method, modules=sorted(modules), n=job["n"], input=job["input"],
                answer=job["answer"], startup=1000, read=500, imports=imports, compute=2000,
                inner=2000+imports, launch=launch)


def synthetic(pin, py):
    blocks = []
    for i, job in enumerate(pin["jobs"]):
        runs = []
        pos = p.SEEDS.index(job["seed"])
        for method in job["orders"][py]:
            bare = method == "Bare"
            first = 70000 if bare else (50000, 50000, 90000, 90000, 90000)[pos]
            runs.append(dict(method=method, venv=500, bootstrap=0 if bare else 600,
                             install=0 if bare else (60000, 60000, 60000, 1000, 1000)[pos],
                             pip=None if bare else "25.1",
                             first=observation(job, method, first),
                             second=observation(job, method, 50000)))
        blocks.append(dict(job=i, runs=runs))
    return dict(py=py, python=f"3.{py[1:]}.0", machine="arm64", macos="15.2",
                wheel=pin["wheels"][py].copy(), lock=p.stamp(pin), blocks=blocks)


def handshake(root):
    events = []

    class Child:
        returncode = 0

        def __enter__(self):
            self.stdout = io.BytesIO(b"^!")
            return self

        def __exit__(self, *args):
            pass

        def communicate(self, ack, timeout):
            need(ack == b"+" and self.stdout.tell() == 2, "handshake order")
            events.append("ack")
            return p.wire([list(sys.version_info[:3]), p.HASH_SEED, {}]), None

    def fake_tick():
        events.append("reading")
        return len(events)*10

    with patch.object(driver, "Popen", return_value=Child()), \
            patch.object(driver, "select", return_value=([True], [], [])):
        row = driver.capture([], root, {}, fake_tick)
    need(events == ["reading"]*3+["ack"] and row == {"startup": 10, "launch": 20}, "stop before ack")


def sequence(pin, root):
    def stage(name, command, folder, env, clock):
        events.append(name)
        required = {"venv": {"venv", "--without-pip"}, "bootstrap": {"ensurepip", "--default-pip"},
                    "install": {"pip", "--no-index", "--no-deps", "--compile", "--no-cache-dir"}}
        need(required[name] <= set(command) and env["PYTHONHASHSEED"] == p.HASH_SEED, "setup flags")
        return 0

    def capture(cmd, folder, env, clock):
        events.append("launch")
        need(cmd[-3] == method and cmd[-1] == "replay" and "-B" in cmd and "-S" not in cmd, "launch")
        obs = observation(pin["jobs"][0], method, 0)
        obs.update({k: 0 for k in p.CLOCKS})
        return obs

    def inspect(*args):
        events.append("inspect")
        return None if method == "Bare" else "25.1"

    for method in p.METHODS:
        events = []
        with patch.object(driver, "setup", stage), patch.object(driver, "capture", capture), \
                patch.object(driver, "inspect_install", inspect):
            driver.arm(root, "local.whl", pin, "313", 0, method, measure=False)
        setup = ["venv"] if method == "Bare" else list(p.SETUP)
        need(events == [*setup, "launch", "launch", "inspect"], "probe before first reply")


def evidence(pin):
    records = {py: synthetic(pin, py) for py in p.BUILDS}
    for py, data in records.items():
        need(p.validate(data, pin) == py and len(p.wire(data)) < 3_800_000, "panel")
    report = "\n".join(tables.report(pin, records))
    need("0.07000 | 0.11000 | 0.63636 | 0/0/5" in report, "sum before median")
    need(tables.outcomes([1, 2, 3, 4, 5], [3]*5)[-1] == "2/1/2", "paired outcomes")
    base = records["313"]
    block = base["blocks"][0]
    bare = next(r for r in block["runs"] if r["method"] == "Bare")
    api = next(r for r in block["runs"] if r["method"] == "Bundled")
    for obj, key, bad in (
            (base, "lock", "0"*64), (base, "blocks", base["blocks"][:-1]),
            (base["wheel"], "sha256", "f"*64), (block, "job", False),
            (block, "runs", block["runs"][::-1]), (bare, "install", 1),
            (api, "pip", "broken"), (api, "bootstrap", True), (api, "venv", -1),
            (api["first"], "launch", 200), (api["first"], "startup", 0),
            (api["first"], "input", "a"*64), (api["first"], "answer", "f"*64),
            (api["first"], "modules", []), (api["second"], "compute", 123)):
        old = obj[key]
        obj[key] = bad
        reject(lambda: p.validate(base, pin))
        obj[key] = old
    bad = deepcopy(pin["wheels"])
    bad["315"]["version"] = "0.20.0"
    reject(lambda: p.manifest(pin["revision"], pin["package"], bad, pin["jobs"]))


if __name__ == "__main__":
    need(driver.diagnostic(ValueError("file /private/location")) == "ValueError", "private path")
    pin = fixture()
    design(pin)
    evidence(pin)
    with TemporaryDirectory() as folder:
        root = Path(folder)
        handshake(root)
        sequence(pin, root)
    print("Synthetic checks passed without installations, wheel imports or study clocks")
