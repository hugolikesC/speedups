"""Compare one complete direct job with Speedups in fresh local Python processes."""
import sys


class Problem(Exception):
    """An actionable diagnostic from the harness."""


def workload(kind, n, seed, unique, path):
    if kind == "file":
        import runpy
        app = runpy.run_path(path, run_name="_try_first_job")
        if not all(callable(app.get(k)) for k in ("make", "convert")):
            raise Problem("provide make(n, seed) and convert(item)")
        if "direct" in app and not callable(app["direct"]):
            raise Problem("direct must be callable")
        return app["make"](n, seed), app["convert"], app.get("direct")
    vocabulary = n if unique else max(1, min(128, n // 16))
    values = ((i % vocabulary) + seed % 991 + 1000 for i in range(n))
    if kind == "text":
        from unicodedata import normalize

        def clean(item):
            return " ".join(normalize("NFKC", item).casefold().split())

        return tuple(f"  CAFE\u0301    Part Ａ  {x}  " for x in values), clean, None

    def price(grams):
        cents = 395 + 75 * ((grams + 499) // 500)
        return cents + (cents * 7 + 50) // 100

    return tuple(values), price, None


def checked_bytes(data):
    """Type-sensitive, independent of sharing. No deserialization of custom data."""
    import marshal

    def check(items):
        for item in items:
            if type(item) is tuple:
                check(item)
            elif type(item) not in (type(None), bool, int, float, complex, str, bytes):
                raise Problem("use plain immutable scalars or nested tuples")

    check(data)
    # Version 2 does not track object aliases. Aliasing may vary with reuse.
    return marshal.dumps(data, 2)


def worker():
    import os
    from time import perf_counter_ns

    _, _, site, method, kind, count, token, unique, path = sys.argv
    n, seed = int(count), int(token)
    channel, ack = sys.stdout.buffer, sys.stdin.buffer
    sys.stdout = sys.stderr
    sys.stdin = None
    sys.path.append(site)
    stage = "loading the job and making inputs"
    try:
        items, convert, direct = workload(kind, n, seed, unique == "1", path)
        if type(items) is not tuple or len(items) != n:
            raise Problem("make must return a plain tuple of exactly n items")
        if "speedups" in sys.modules:
            raise Problem("the workload loaded Speedups before the comparison")
        stage = "importing or running " + method
        start = perf_counter_ns()
        if method == "direct":
            result = direct(items) if direct is not None else tuple(map(convert, items))
        elif method == "map_once":
            from speedups.first import map_once
            result = map_once(convert, items)
        else:
            from speedups.first import map_bundled
            result = map_bundled(convert, items)
        elapsed = perf_counter_ns() - start
        channel.write(b"!")
        channel.flush()
        if ack.read(1) != b"+":
            raise Problem("no parent acknowledgment")
        stage = "checking the complete answer"
        if method == "direct" and "speedups" in sys.modules:
            raise Problem("direct must run without importing Speedups")
        if method != "direct":
            module = os.path.realpath(sys.modules["speedups.first"].__file__)
            if module != os.path.realpath(os.path.join(site, "speedups", "first.py")):
                raise Problem("unexpected Speedups package origin")
            if ("speedups._fused" in sys.modules) != (method == "map_bundled"):
                raise Problem("unexpected native extension state")
        if type(result) is not tuple or len(result) != n:
            raise Problem("wrong reply container or length")
        from hashlib import sha256
        import json
        job = checked_bytes(items)
        answer = checked_bytes(result)
        if answer != checked_bytes(tuple(map(convert, items))):
            raise Problem("reply differs from tuple(map(convert, items))")
        receipt = [elapsed, len(set(items)), sha256(job).hexdigest(),
                   sha256(answer).hexdigest(), direct is not None]
        channel.write(json.dumps(receipt).encode("ascii"))
        channel.flush()
    except BaseException as error:
        # Avoid printing application data, file paths, exception values or tracebacks.
        reason = str(error) if type(error) is Problem else type(error).__name__
        channel.write(("?Failed while " + stage + " (" + reason + ")").encode("ascii", "replace"))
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
            if dist.version not in ("0.20.0", "0.21.0"):
                raise Problem("use the installed speedups-lab 0.20.0 or 0.21.0 wheel in this interpreter")
            package = dist.locate_file("speedups")
            if not (package / "first.py").is_file():
                raise Problem("use a regular wheel installation")
            if bundled and not any((package / ("_fused" + s)).is_file()
                                   for s in machinery.EXTENSION_SUFFIXES):
                raise Problem("no matching native extension, omit --bundled or use the native wheel")
            return str(package.parent.resolve()), dist.version
    raise Problem("no installed speedups-lab wheel found, use its virtual environment's Python")


def orders(methods, seed):
    from itertools import permutations
    rows = list(permutations(methods))
    start = seed % len(rows)
    return rows[start:] + rows[:start]


def observe(site, args, n, seed, method):
    import json
    from pathlib import Path
    import subprocess
    from threading import Timer
    from time import perf_counter_ns

    cmd = [sys.executable, "-I", "-B", "-S", str(Path(__file__).resolve()), "_worker",
           site, method, args.job, str(n), str(seed), str(int(args.unique)), str(args.file or "-")]
    before = perf_counter_ns()
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0,
                          stderr=subprocess.DEVNULL) as child:
        # A blocking one-byte read also works on Windows pipes.
        watchdog = Timer(args.timeout, child.kill)
        watchdog.daemon = True
        watchdog.start()
        try:
            ready = child.stdout.read(1)
            launch = perf_counter_ns() - before
            data, _ = child.communicate(b"+" if ready == b"!" else None, timeout=args.timeout)
        except BaseException:
            child.kill()
            child.communicate()
            raise
        finally:
            watchdog.cancel()
    if ready == b"?":
        data = b"?" + data
    if child.returncode or ready != b"!":
        if data.startswith(b"?Failed while "):
            raise Problem(data[1:240].decode("ascii", "replace"))
        raise Problem("worker failed or timed out, check the job and --timeout")
    try:
        inner, count, items, result, custom = json.loads(data)
    except (ValueError, TypeError):
        raise Problem("worker protocol failed, avoid writing to native output streams") from None
    if not (type(inner) is int and 0 < inner < launch and type(count) is int
            and 1 <= count <= n and type(custom) is bool):
        raise Problem("invalid worker timing or count")
    sample = dict(method=method, launch_ns=launch, import_to_result_ns=inner)
    return sample, (count, items, result, custom)


def collect(args):
    site, version = installed(args.bundled)
    methods = ("direct", "map_once") + (("map_bundled",) if args.bundled else ())
    blocks, custom = [], None
    for n in args.size:
        for index in range(args.rounds):
            seed = args.seed + index
            expected = None
            for order in orders(methods, seed):
                samples = []
                for method in order:
                    try:
                        sample, identity = observe(site, args, n, seed, method)
                    except Problem as error:
                        raise Problem(f"{method}, n={n}, seed={seed}. {error}") from None
                    if expected is None:
                        expected = identity
                    if expected != identity:
                        raise Problem(f"n={n}, seed={seed}. Inputs or replies differ across workers")
                    if custom is not None and custom != identity[-1]:
                        raise Problem("direct function changed between workers")
                    custom = identity[-1]
                    samples.append(sample)
                blocks.append(dict(n=n, seed=seed, distinct=expected[0], samples=samples))
    return dict(python=".".join(map(str, sys.version_info[:3])), speedups=version,
                job=args.job, unique=args.unique if args.job != "file" else None,
                custom_direct=custom, rounds=args.rounds, blocks=blocks)


def summary(report):
    from statistics import median
    blocks = report["blocks"]
    for n in dict.fromkeys(block["n"] for block in blocks):
        subset = [b for b in blocks if b["n"] == n]
        rows = [{s["method"]: s for s in block["samples"]} for block in subset]
        counts = [b["distinct"] for b in subset]
        for metric in ("launch_ns", "import_to_result_ns"):
            direct = [row["direct"][metric] for row in rows]
            for method in ("direct", "map_once", "map_bundled"):
                if method not in rows[0]:
                    continue
                samples = [row[method][metric] for row in rows]
                offsets = [x-y for x, y in zip(direct, samples)]
                yield dict(n=n, distinct_min=min(counts), distinct_max=max(counts),
                           metric=metric, method=method, observations=len(rows),
                           median_ns=median(samples), direct_over_method=median(direct)/median(samples),
                           wins=sum(x > 0 for x in offsets), ties=offsets.count(0),
                           losses=sum(x < 0 for x in offsets))


def display(report):
    control = "custom direct(items)" if report["custom_direct"] else "tuple(map(convert, items))"
    print(f"Python {report['python']}   speedups-lab {report['speedups']}   {report['job']}   {control}")
    print("Launch includes Python, job setup, inputs, imports, computation and ready signal.")
    print("Inner starts after inputs, before library import or direct computation.")
    print("Both exclude correctness checks, answer transfer, process exit and installation.")
    print("Direct / method > 1 favors the method. W/T/L compares paired times against direct.")
    for metric, title in [("launch_ns", "Launch to ready"), ("import_to_result_ns", "Inner")]:
        print(f"\n{title}")
        print(f"{'items':>9} {'distinct':>12} {'method':<12} {'runs':>5} {'median ms':>12} "
              f"{'ratio':>9} {'W/T/L':>11}")
        for s in report["summary"]:
            if s["metric"] != metric:
                continue
            low, high = s["distinct_min"], s["distinct_max"]
            count = str(low) if low == high else f"{low}-{high}"
            outcomes = f"{s['wins']}/{s['ties']}/{s['losses']}" if s["method"] != "direct" else "-"
            print(f"{s['n']:>9} {count:>12} {s['method']:<12} {s['observations']:>5} "
                  f"{s['median_ns']/1e6:>12.5f} {s['direct_over_method']:>9.4f} {outcomes:>11}")
    print("\nFresh processes can share warm filesystem caches. Small differences can be noise.")


def main(argv=None):
    import argparse
    import json
    from pathlib import Path

    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    job = cli.add_mutually_exclusive_group()
    job.add_argument("--job", choices=("text", "number"), default="text")
    job.add_argument("--file", type=Path, help="trusted local Python workload with make and convert")
    cli.add_argument("--size", type=int, nargs="+", default=[16, 1024, 65536], metavar="N")
    cli.add_argument("--rounds", type=int, default=2, help="full order sets, one seed per set")
    cli.add_argument("--seed", type=int, default=73, help="first input seed")
    cli.add_argument("--unique", action="store_true", help="all distinct built-in inputs")
    cli.add_argument("--bundled", action="store_true", help="include map_bundled from a native wheel")
    cli.add_argument("--timeout", type=int, default=120, help="seconds per child including checks")
    cli.add_argument("--json", type=Path, metavar="NEW", help="write observations and summary")
    args = cli.parse_args(argv)
    if min(*args.size, args.rounds, args.timeout) <= 0 or len(set(args.size)) != len(args.size):
        cli.error("choose distinct positive sizes and positive rounds and timeout")
    if args.file:
        if args.unique or args.file.suffix != ".py" or not args.file.is_file():
            cli.error("--file needs a local .py file and cannot be combined with --unique")
        args.job, args.file = "file", args.file.resolve()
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
