"""Generated snapshots of build target definitions and build result panels."""
import json
from random import Random


_PACKAGES = (
    ("core", ()),
    ("unicode", ("core",)),
    ("files", ("core",)),
    ("tokens", ("unicode",)),
    ("syntax", ("tokens",)),
    ("colors", ("syntax",)),
    ("search", ("files", "unicode")),
    ("format", ("syntax",)),
    ("preview", ("colors", "format")),
    ("project", ("files", "search")),
    ("editor", ("preview", "project")),
    ("cli", ("project", "format")),
)
_PLATFORMS = ("linux-x64", "mac-arm64", "windows-x64")


def _snapshots(rows, rng):
    # Assign versions by exact ordered payload text, including across rollbacks.
    versions, frames = {}, []
    for records in rows:
        names = list(records)
        rng.shuffle(names)
        table, values = {}, {}
        for name in names:
            text = json.dumps(records[name], ensure_ascii=True, separators=(",", ":"), allow_nan=False)
            code = versions.setdefault(text, len(versions))
            table[name] = code
            if code not in values:
                values[code] = json.loads(text)  # Detach mutable containers from earlier snapshots.
        frames.append((table, values))
    return frames


def _library(name):
    return f"//src/{name}:lib"


def _graph(rng):
    """An editor refreshes its build graph during a compiler policy migration."""
    order = [name for name, _ in _PACKAGES]
    rng.shuffle(order)
    tests = {}
    for name, _ in _PACKAGES:
        for suite in ("unit", "smoke"):
            tests[f"//test/{name}:{suite}"] = {
                "rule": "test", "deps": [_library(name)],
                "source": f"tests/{name}/{suite}.cc",
                "options": {"timeout_s": rng.choice((30, 60, 90)), "sandbox": True},
            }

    # Roll back the final two changes and reapply them individually.
    progress = list(range(len(order) + 1)) + [12, 10, 11, 12, 12]
    for step, enabled in enumerate(progress):
        rows = tests.copy()
        for name, deps in _PACKAGES:
            rows[_library(name)] = {
                "rule": "library", "deps": [_library(dep) for dep in deps],
                "sources": [f"{name}/api.cc", f"{name}/impl.cc"],
                "compile": {"standard": "c++20", "warnings_as_errors": name in order[:enabled]},
            }
        for tool in ("editor", "cli"):
            rows[f"//bin:{tool}"] = {
                "rule": "executable", "deps": [_library(tool)], "source": f"{tool}/main.cc",
            }
        rows["//:default"] = rows["//bin:editor"]
        if 4 <= step < 16:
            rows['//test/format:roundtrip["fr-CA"]'] = {
                "rule": "test", "deps": [_library("format"), _library("unicode")],
                "source": "tests/format/roundtrip.cc",
                "options": {"locale": "fr-CA", "fixture": "café.txt", "timeout_s": 90},
            }
        if step >= 7:
            rows["//test/unicode:exemples-é"] = rows.pop("//test/unicode:smoke")
        yield rows


def _report(revision, label, plan, now):
    start, lengths, failure, size = plan
    stages = []
    waiting = failed = False
    for stage, length in zip(("compile", "test", "package"), lengths):
        seconds = None
        if failed:
            state = "skipped"
        elif waiting:
            state = "blocked"
        elif now < start:
            state, waiting = "queued", True
        elif now < start + length:
            state, waiting, seconds = "running", True, now - start
        else:
            failed = stage == failure
            state, seconds = ("failed" if failed else "passed"), length
        stages.append({"step": stage, "state": state, "seconds": seconds})
        start += length
    artifact = None if waiting or failed else {"path": f"dist/{label}.zip", "bytes": size}
    return {"revision": revision, "steps": stages, "artifact": artifact}


def _matrix(rng):
    """Thirty-second polls from three revisions of independent build jobs."""
    labels = [f"{platform}/{name}" for platform in _PLATFORMS for name, _ in _PACKAGES]
    optional = [label for label in labels if not label.endswith("/cli")]
    promoted, baseline = {}, {}
    for cycle in range(3):
        revision = f"r{cycle + 1}-{rng.getrandbits(40):010x}"
        failures = dict(zip(rng.sample(optional, 3), ("compile", "test", "test")))
        plans = {}
        for label in labels:
            lengths = (rng.randint(38, 71), rng.randint(24, 58), rng.randint(7, 21))
            plans[label] = (rng.randint(1, 20), lengths, failures.get(label),
                            rng.randint(80_000, 4_000_000))
        if cycle == 2:
            promoted = baseline  # Restore the first release during a rollout reversal.
        for now in range(0, 211, 30):
            rows = {key: _report(revision, key, plan, now) for key, plan in plans.items()}
            if now == 180:
                promoted = {f"release/{p}": rows[f"{p}/cli"] for p in _PLATFORMS}
                if cycle == 0:
                    baseline = promoted
            yield rows | promoted


def cases(seed: int) -> dict[str, list[tuple[dict[str, int], dict[int, object]]]]:
    seeds = Random(seed)

    def collect(generate):
        data, order = Random(seeds.getrandbits(64)), Random(seeds.getrandbits(64))
        return _snapshots(generate(data), order)

    return {"build-graph-edits": collect(_graph), "build-matrix-results": collect(_matrix)}
