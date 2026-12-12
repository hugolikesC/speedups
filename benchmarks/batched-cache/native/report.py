"""Validate sampled clocks, record compilation cost separately and compare with LRU."""
import runner as r
from runner import m, require, t

base = m.load("report.py")


def groups():
    builds = {}
    for stage in r.SPLITS:
        for k in m.CAPS:
            for tag in t.VERSIONS:
                files, runs = t.load(r.HERE, f"{stage}-{k}", tag, m.SEEDS, r.verify)
                for run in runs:
                    build = (run["compiler"], run["build_ns"], run["os"], run["machine"])
                    require(build == builds.setdefault(tag, build), "inconsistent build metadata")
                g = t.comparison(files, runs, controls=m.SIMPLE)
                g.update(stage=stage, k=k, build=builds[tag])
                yield g


def costs(data):
    print("""## Cost to compile

Each interpreter built both helpers once for its entire series. These
single observations include starting the compiler, writing the extension
and locating the SDK when necessary. They exclude import and are outside
the repeated timers. Differences in the filesystem cache can affect
single builds. Users of the standard package need neither build.
""")
    t.table("Python", "OS", "Machine", "Compiler", "Flat ms", "Chain ms")
    seen = set()
    for g in data:
        version = g["version"]
        if version in seen:
            continue
        seen.add(version)
        compiler, ns, os, machine = g["build"]
        t.row(version, os, machine, compiler,
              *(f"{ns[k]/1e6:.3f}" if k in ns else "–" for k in r.NATIVE))
    print()


def overview(data):
    t.table("Suite", "K", "Python", "Direct ms", "LRU ms", "Package ms", "Flat ms", "Chain ms",
            "LRU / flat", "LRU / chain", "Package / flat", "Package / chain")
    for g in data:
        times = g["totals"]
        t.row(g["stage"], g["k"], g["version"],
              *(t.ms(times[key]) if key in times else "–"
                for key in ("direct", "lru", "package", "flat", "chain")),
              *(f"{times[control]/times[key]:.4f}" if key in times else "–"
                for control in ("lru", "package") for key in r.NATIVE))
    print()


def main():
    data = list(groups())
    print("""# Moving the batch loop into C

[Study plan](PLAN.md) · [Reproduction and limitations](README.md)

The first row gives the primary comparison of flat with the standard
library LRU. The earlier applications and Git workloads are known.
The transfer views read terms from guides and names from Python files.
They were prepared separately. Every run includes cold cache setup and
all ordered answer lists. Each admitted scratch implementation has the
same verified call minimum. Native compilation and loading are separate.
""")
    overview(data)
    costs(data)
    print("## Primary method and baseline sensitivity\n")
    base.definitions()
    base.summary(data, "flat")
    if "chain" in data[0]["times"]:
        print("## Secondary native method\n")
        base.summary(data, "chain")
    for g in data:
        base.detail(g, "flat")
    print("[Back to the application study](../README.md)")


if __name__ == "__main__":
    main()
