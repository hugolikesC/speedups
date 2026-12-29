"""Compare calendar labels from one batch of events in fresh local Python processes."""
import sys

VERSION = "0.21.0"
LIMIT = 100_000
BASE = ("direct", "dictionary", "map_stages")
NATIVE = "map_stages_bundled"
FORMAT = "expected YYYY-MM-DD, a tab and a 1-96 character printable ASCII ID without spaces"


class Problem(Exception):
    """An actionable error that contains no file paths or event data."""


def local_rows(path):
    rows = []
    with open(path, "rb") as f:
        while raw := f.readline(110):
            if len(rows) == LIMIT:
                raise Problem(f"local file exceeds {LIMIT} rows")
            if raw.endswith(b"\n"):
                raw = raw[:-1].removesuffix(b"\r")
            if (not 12 <= len(raw) <= 107 or raw[10] != 9 or raw[4] != 45 or raw[7] != 45
                    or not (raw[:4]+raw[5:7]+raw[8:10]).isdigit()
                    or not all(33 <= c <= 126 for c in raw[11:])):
                raise Problem(FORMAT)
            rows.append(raw.decode("ascii"))
    if not rows:
        raise Problem("provide at least one event")
    return tuple(rows)


def workload(n, seed, unique, path):
    if path:
        return local_rows(path)
    from datetime import date
    width = n if unique else max(1, min(64, n // 16))
    start = date(2000, 1, 1).toordinal() + seed % 366
    labels = tuple(date.fromordinal(start+i).isoformat() for i in range(width))
    return tuple(f"{labels[i % width]}\tE{i}" for i in range(n))


def prepare(record):
    return record[:10]


def functions(job):
    if job == "month":
        return lambda day: day[:7]
    from datetime import date

    def week(day):
        year, number, _ = date.fromisoformat(day).isocalendar()
        return f"{year:04d}-W{number:02d}"

    return week


def dictionary(finish, items):
    """One pass. Valid calendar labels are always strings."""
    values, output = {}, []
    for item in items:
        day = prepare(item)
        label = values.get(day)
        if label is None:
            label = values[day] = finish(day)
        output.append(label)
    return tuple(output)


def evaluate(method, finish, items):
    if method == "direct":
        return tuple(map(finish, map(prepare, items)))
    if method == "dictionary":
        return dictionary(finish, items)
    if method == "map_stages":
        from speedups.first import map_stages
        return map_stages(prepare, finish, items)
    if method == NATIVE:
        from speedups.first import map_stages_bundled
        return map_stages_bundled(prepare, finish, items)
    raise Problem("unknown method")


def checked(job, items, reply):
    """Reconstruct every label independently and keep comparison digests private."""
    from datetime import date
    from hashlib import sha256
    import marshal

    if type(reply) is not tuple or len(reply) != len(items):
        raise Problem("wrong answer type or length")
    days = set()
    for row, answer in zip(items, reply):
        text, _ = row.split("\t")
        days.add(text)
        day = date(*map(int, text.split("-")))
        if job == "week":
            iso = day.isocalendar()
            wanted = "%04d-W%02d" % (iso.year, iso.week)
        else:
            wanted = "%04d-%02d" % (day.year, day.month)
        if type(answer) is not str or answer != wanted:
            raise Problem("wrong calendar label or order")

    def mark(values):
        # Version 2 does not encode whether equal strings shared storage.
        return sha256(marshal.dumps(values, 2)).hexdigest()

    return len(items), len(set(items)), len(days), mark(items), mark(reply)


def origin(site, method):
    import os
    if method in BASE[:2]:
        if "speedups" in sys.modules:
            raise Problem("reference unexpectedly loaded Speedups")
        return
    first = os.path.realpath(sys.modules["speedups.first"].__file__)
    package = os.path.join(site, "speedups")
    if first != os.path.realpath(os.path.join(package, "first.py")):
        raise Problem("unexpected Speedups installation")
    if ("speedups._fused" in sys.modules) != (method == NATIVE):
        raise Problem("unexpected native extension state")
    if method == NATIVE:
        from importlib.machinery import EXTENSION_SUFFIXES
        path = os.path.realpath(sys.modules["speedups._fused"].__file__)
        if not any(path == os.path.realpath(os.path.join(package, "_fused"+s))
                   for s in EXTENSION_SUFFIXES):
            raise Problem("unexpected extension origin")


def worker():
    from time import perf_counter_ns
    _, _, site, method, job, size, token, unique, path = sys.argv
    channel, ack = sys.stdout.buffer, sys.stdin.buffer
    sys.stdout, sys.stdin = sys.stderr, None
    sys.path.append(site)
    stage = "reading events"
    try:
        items = workload(int(size), int(token), unique == "1", path)
        finish = functions(job)
        if "speedups" in sys.modules:
            raise Problem("Speedups loaded before the comparison")
        stage = "importing or executing " + method
        start = perf_counter_ns()
        result = evaluate(method, finish, items)
        elapsed = perf_counter_ns() - start
        channel.write(b"!")
        channel.flush()
        if ack.read(1) != b"+":
            raise Problem("parent did not acknowledge the result")
        stage = "checking complete results"
        origin(site, method)
        identity = checked(job, items, result)
        import json
        channel.write(json.dumps([elapsed, *identity]).encode("ascii"))
        channel.flush()
    except BaseException as error:
        if type(error) is Problem:
            reason = str(error)
        elif type(error) is ValueError:
            reason = "expected valid calendar dates"
        else:
            reason = type(error).__name__
        channel.write(f"?Failure while {stage} ({reason})".encode("ascii", "replace"))
        channel.flush()
        return 1
    return 0


def installed(bundled):
    from importlib import machinery, metadata
    import site
    for folder in site.getsitepackages():
        for dist in metadata.distributions(name="speedups-lab", path=[folder]):
            if dist.metadata.get("Name", "").lower().replace("_", "-") != "speedups-lab":
                continue
            package = dist.locate_file("speedups")
            if dist.version != VERSION or not (package / "first.py").is_file():
                raise Problem("use an installed speedups-lab " + VERSION + " wheel")
            if bundled and not any((package / ("_fused"+s)).is_file()
                                   for s in machinery.EXTENSION_SUFFIXES):
                raise Problem("missing native extension, omit --bundled or install the native wheel")
            return str(package.parent.resolve())
    raise Problem("use the Python interpreter with speedups-lab " + VERSION + " installed")


def orders(methods, seed):
    """Each method occupies every position equally often, with balanced ordered neighbors."""
    n = len(methods)
    base = (0, 1, 2) if n == 3 else (0, 1, 3, 2)
    rows = [tuple(methods[(k+i+seed) % n] for k in base) for i in range(n)]
    if n == 3:
        rows += [row[::-1] for row in rows]
    return rows


def observe(site, args, n, seed, method):
    import json
    from pathlib import Path
    import subprocess
    from threading import Timer
    from time import perf_counter_ns

    cmd = [sys.executable, "-I", "-B", "-S", str(Path(__file__).resolve()), "_worker",
           site, method, args.job, str(n), str(seed), str(int(args.unique)), str(args.file or "")]
    start = perf_counter_ns()
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0,
                          stderr=subprocess.DEVNULL) as child:
        timer = Timer(args.timeout, child.kill)
        timer.daemon = True
        timer.start()
        try:
            ready = child.stdout.read(1)
            launch = perf_counter_ns() - start
            data, _ = child.communicate(b"+" if ready == b"!" else None, timeout=args.timeout)
        except BaseException:
            child.kill()
            child.communicate()
            raise
        finally:
            timer.cancel()
    if ready == b"?":
        data = b"?" + data
    if child.returncode or ready != b"!":
        if data.startswith(b"?Failure while "):
            raise Problem(data[1:240].decode("ascii", "replace"))
        raise Problem("worker failed or timed out, check the installation and --timeout")
    try:
        inner, count, records, days, raw, answer = json.loads(data)
    except (ValueError, TypeError):
        raise Problem("invalid worker response") from None
    if not (all(type(x) is int for x in (inner, count, records, days)) and 0 < inner < launch
            and 1 <= days <= records <= count <= LIMIT and (not n or count == n)
            and all(type(x) is str and len(x) == 64 for x in (raw, answer))):
        raise Problem("invalid worker measurements")
    return (dict(method=method, launch_ns=launch, import_to_result_ns=inner),
            (count, records, days, raw, answer))


def collect(args):
    site = installed(args.bundled)
    methods = BASE + ((NATIVE,) if args.bundled else ())
    blocks = []
    local = None
    for n in args.size:
        for offset in range(args.rounds):
            seed = args.seed + offset
            expected = local
            for order in orders(methods, seed):
                samples = []
                for method in order:
                    try:
                        sample, identity = observe(site, args, n, seed, method)
                    except Problem as error:
                        raise Problem(f"{method} failed. {error}") from None
                    if expected is None:
                        expected = identity
                    if identity != expected:
                        raise Problem("event rows or results differed across workers")
                    samples.append(sample)
                count, records, days, _, _ = expected
                blocks.append(dict(n=count, distinct_records=records, distinct_days=days, seed=seed,
                                   samples=samples))
            if args.file:
                local = expected
    return dict(python=".".join(map(str, sys.version_info[:3])), speedups=VERSION, job=args.job,
                source="local" if args.file else "unique" if args.unique else "shared",
                rounds=args.rounds, blocks=blocks)


def summary(report):
    from statistics import median
    blocks = report["blocks"]
    for n in dict.fromkeys(b["n"] for b in blocks):
        group = [b for b in blocks if b["n"] == n]
        rows = [{s["method"]: s for s in b["samples"]} for b in group]
        for metric in ("launch_ns", "import_to_result_ns"):
            for method in (*BASE, NATIVE):
                if method not in rows[0]:
                    continue
                times = [row[method][metric] for row in rows]
                mid = median(times)
                references = {}
                for control in BASE[:2]:
                    baseline = [row[control][metric] for row in rows]
                    wins = sum(a > b for a, b in zip(baseline, times))
                    ties = sum(a == b for a, b in zip(baseline, times))
                    references[control] = dict(ratio=median(baseline)/mid, wins=wins, ties=ties,
                                               losses=len(times)-wins-ties)
                yield dict(n=n, days=group[0]["distinct_days"], method=method, metric=metric,
                           observations=len(times), median_ns=mid, comparisons=references)


def display(report):
    print("Python", report["python"], "  speedups-lab", VERSION, " ", report["source"], report["job"])
    print("Launch includes Python startup, making or reading events, imports, work and ready signal.")
    print("Inner starts with events ready, before importing Speedups or running a reference.")
    print("Above 1 favors the method. W/T/L counts paired wins, ties and losses against each reference.")
    for metric, title in (("launch_ns", "Launch to ready"), ("import_to_result_ns", "Inner")):
        print("\n" + title)
        print(f"{'items':>7} {'days':>7} {'method':<18} {'runs':>4} {'median ms':>11} "
              f"{'direct/x':>9} {'W/T/L':>9} {'dict/x':>9} {'W/T/L':>9}")
        for row in report["summary"]:
            if row["metric"] != metric:
                continue
            method = row["method"]
            cells = []
            for ref, comparison in row["comparisons"].items():
                counts = "/".join(str(comparison[x]) for x in ("wins", "ties", "losses"))
                cells.append(f"{comparison['ratio']:9.4f} {counts if method != ref else '-':>9}")
            print(f"{row['n']:7} {row['days']:7} {method:<18} {row['observations']:4} "
                  f"{row['median_ns']/1e6:11.5f}", *cells)
    print("\nFresh processes can share filesystem caches. Small differences can be noise.")


def main(argv=None):
    import argparse
    import json
    from pathlib import Path

    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--job", choices=("week", "month"), default="week", help="calendar projection")
    cli.add_argument("--file", type=Path, metavar="ROWS.tsv", help="local data, one event per line")
    cli.add_argument("--size", type=int, nargs="+", metavar="N", help="synthetic batch sizes")
    cli.add_argument("--unique", action="store_true", help="use distinct synthetic dates")
    cli.add_argument("--rounds", type=int, default=1, help="full order sets")
    cli.add_argument("--seed", type=int, default=73, help="first order and synthetic date offset")
    cli.add_argument("--bundled", action="store_true", help="also compare map_stages_bundled")
    cli.add_argument("--timeout", type=int, default=120, help="seconds per child including checks")
    cli.add_argument("--json", type=Path, metavar="NEW", help="write aggregate counts and timings")
    args = cli.parse_args(argv)
    if min(args.rounds, args.timeout) <= 0:
        cli.error("use positive rounds and timeout")
    if args.file is not None:
        if args.unique or args.size or args.file.suffix.lower() != ".tsv" or not args.file.is_file():
            cli.error("--file needs a regular .tsv file and excludes --unique and --size")
        args.file, args.size = args.file.resolve(), [0]
    else:
        args.size = args.size or [16, 4096, 65536]
        if min(args.size) < 1 or max(args.size) > LIMIT or len(set(args.size)) != len(args.size):
            cli.error(f"choose distinct sizes from 1 to {LIMIT}")
    if args.json and (args.json.exists() or args.json.is_symlink() or not args.json.parent.is_dir()):
        cli.error("--json needs an unused file name in an existing directory")
    report = collect(args)
    report["summary"] = list(summary(report))
    if args.json:
        with args.json.open("x", encoding="utf8") as f:
            json.dump(report, f, ensure_ascii=True, allow_nan=False, indent=2)
            f.write("\n")
    display(report)


if __name__ == "__main__":
    if sys.argv[1:2] == ["_worker"]:
        raise SystemExit(worker())
    try:
        main()
    except Problem as error:
        raise SystemExit(str(error)) from None
    except Exception as error:
        raise SystemExit("Comparison stopped due to " + type(error).__name__) from None
