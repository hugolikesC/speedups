"""Fresh-process basket comparison, output verification and offline reporting."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
METHODS = ("plain", "checked", "trusted", "native")
LENGTHS = (2, 16, 256, 4096)
STUDY = ("worker.py", "driver.py", "PLAN.md")
PACKAGE = ("__init__.py", "nested.py", "fastqueries.py", "queries.c")
FLAGS = ("-I", "-B", "-S")


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(data):
    return sha256(data).hexdigest()


def expected(length):
    """Independent running price matrix and complete, integer-only oracle."""
    rates = [[1050 + 13*i + premium for i in range(64)] for premium in (0, 37)]
    source = [0, 1] * 4
    result = bytearray()
    for step in range(length):
        sku = (step // 2 * 29) % 64
        group = sku // 8
        if step % 16 == 14:
            source[group] = 1 - source[group]
        seller = source[group]
        rates[1 - seller if step % 2 else seller][sku] += 1
        lines, sums = [], [0] * 8
        for i in range(64):
            vendor = source[i // 8]
            units = i * 11 % 36 + 1
            gross = units * rates[vendor][i]
            discount = (0 if units < 12 else 1 if units < 24 else 3)
            rebate = (gross * discount + 49) // 100
            cartons = 1 + (units - 1) // 6
            cost = gross - rebate + cartons * (90, 120)[vendor]
            sums[i // 8] += cost
            lines.append(cost)
        total = sum(sums)
        other = 8 * group + ((sku % 8) + 3) % 8
        row = (total, sums[group], lines[sku], lines[other], rates[seller][sku], seller, total)
        result.extend(("(" + ", ".join(map(str, row)) + ")\n").encode("ascii"))
    return bytes(result)


def schedule(index):
    # One excluded round, then two balanced blocks with different labelings.
    names = METHODS[index:] + METHODS[:index]
    yield names
    for permutation in ((0, 1, 2, 3), (0, 2, 3, 1)):
        for shift in range(4):
            yield tuple(names[permutation[(shift + i) % 4]] for i in (0, 1, 3, 2))


def source_files(root):
    files = {f: (HERE / f).read_bytes() for f in STUDY}
    files.update({f: (root / "speedups" / f).read_bytes() for f in PACKAGE})
    return files


def hashes(files):
    return {name: digest(data) for name, data in files.items()}


def launch(files, filename, binary, method, length, want, timed):
    with TemporaryDirectory() as folder:
        root = Path(folder)
        (root / "worker.py").write_bytes(files["worker.py"])
        if method != "plain":
            pkg = root / "speedups"
            pkg.mkdir()
            wrapper = "fastqueries.py" if method == "native" else "nested.py"
            for name in ("__init__.py", wrapper):
                (pkg / name).write_bytes(files[name])
        if method == "native":
            (root / filename).write_bytes(binary)
        command = [sys.executable, *FLAGS, "worker.py", method, str(length), filename]
        args = dict(cwd=folder, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE)
        if timed:
            start = perf_counter_ns()
        child = subprocess.run(command, **args)
        ns = perf_counter_ns() - start if timed else None
        if child.returncode or child.stderr:
            raise RuntimeError((method, length, child.returncode, child.stderr[:2000]))
        require(child.stdout == want, ("incorrect output", method, length))
        return [method, ns, len(child.stdout), digest(child.stdout)]


def run(root, library, timed):
    files = source_files(root)
    name = library.name
    require(name == "_fastqueries" + sysconfig.get_config_var("EXT_SUFFIX"), "library name")
    binary = library.read_bytes()
    data = dict(schema=1, python=platform.python_version(), platform=sys.platform,
                machine=platform.machine(), flags=list(FLAGS), files=hashes(files),
                binary=dict(name=name, bytes=len(binary), sha256=digest(binary)), cases=[])
    for index, n in enumerate(LENGTHS):
        want = expected(n)
        rows = []
        for order in schedule(index):
            rows.append([launch(files, name, binary, m, n, want, timed) for m in order])
            if not timed:
                break
        data["cases"].append(dict(length=n, warm=rows[0], rounds=rows[1:]))
    return data


def verify(data):
    """Check run protocol, local study source and independent complete-output hashes."""
    require(type(data["schema"]) is int and data["schema"] == 1, "schema")
    require(data["flags"] == list(FLAGS), "child flags")
    require(data["platform"] in ("darwin", "linux") and
            type(data["machine"]) is str and data["machine"], "platform")
    version = data["python"].split(".")
    name = data["binary"]["name"]
    require(version[0] == "3" and len(version) == 3 and int(version[1]) >= 10 and
            name.startswith("_fastqueries.cpython-3" + version[1] + "-") and name.endswith(".so"),
            "CPython or binary name")
    size = data["binary"]["bytes"]
    require(type(size) is int and size > 0, "binary size")
    require(set(data["files"]) == set(STUDY + PACKAGE), "file list")
    for code in (*data["files"].values(), data["binary"]["sha256"]):
        require(len(code) == 64 and bytes.fromhex(code).hex() == code, "source hash")
    for file in STUDY:
        require(data["files"][file] == digest((HERE / file).read_bytes()), "study source " + file)
    require(len(data["cases"]) == len(LENGTHS), "case count")
    for i, (n, case) in enumerate(zip(LENGTHS, data["cases"])):
        want = expected(n)
        signature = [len(want), digest(want)]
        require(type(case["length"]) is int and case["length"] == n, "length")
        require(len(case["rounds"]) == 8, "round count")
        for order, rows in zip(schedule(i), [case["warm"], *case["rounds"]], strict=True):
            require([row[0] for row in rows] == list(order), "unbalanced order")
            for row in rows:
                require(type(row[1]) is int and row[1] > 0, "nanoseconds")
                require(type(row[2]) is int and row[2:] == signature, "complete reply")
    return True


def report(data):
    verify(data)
    print("CPython", data["python"], data["platform"], data["machine"])
    print("| Frames | Bytes | Plain ms | Checked ms | Trusted ms | Native ms | Checked/native |")
    print("|---:|---:|---:|---:|---:|---:|---:|")
    for c in data["cases"]:
        med = [median(row[1] for trial in c["rounds"] for row in trial if row[0] == m)
               for m in METHODS]
        print("|", c["length"], "|", c["warm"][0][2], "|",
              " | ".join(f"{x / 1e6:.3f}" for x in med), "|", f"{med[1]/med[3]:.2f}x |")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--measure", type=Path, metavar="NEW.json")
    mode.add_argument("--check", action="store_true", help="16 untimed launches")
    mode.add_argument("--verify", type=Path, metavar="RECORD.json")
    mode.add_argument("--report", type=Path, metavar="RECORD.json")
    parser.add_argument("--binary", type=Path, help="trusted library for this interpreter")
    parser.add_argument("--checkout", type=Path, help="trusted package source root")
    args = parser.parse_args()
    if args.verify or args.report:
        data = json.loads((args.verify or args.report).read_bytes())
        if args.checkout:
            require(hashes(source_files(args.checkout)) == data["files"], "package source mismatch")
        if args.binary:
            binary = args.binary.read_bytes()
            require(data["binary"] == dict(name=args.binary.name, bytes=len(binary),
                                           sha256=digest(binary)), "binary mismatch")
        if args.report:
            report(data)
        else:
            verify(data)
            print("Verified all 144 recorded trials against independent output digests.")
        return
    root = (args.checkout or HERE.parents[3]).resolve()
    if args.check:
        with TemporaryDirectory() as tmp:
            library = args.binary
            if library is None:
                sys.path.insert(0, str(root))
                from speedups.fastqueries import build
                library = build(tmp)
            smoke = run(root, library, False)
        for case in smoke["cases"]:
            _, _, count, signature = case["warm"][0]
            print(case["length"], count, signature)
        print("16 untimed fresh processes returned the expected complete streams.")
        return
    if not args.binary or args.measure.exists():
        parser.error("--measure requires --binary and a new output path")
    data = run(root, args.binary, True)
    verify(data)
    with args.measure.open("x", encoding="ascii") as out:
        json.dump(data, out, indent=2, sort_keys=True)
        out.write("\n")


if __name__ == "__main__":
    main()
