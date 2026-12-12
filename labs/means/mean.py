#!/usr/bin/env python3
"""Compute a fixed-point arithmetic-geometric mean with durable progress.

Inputs are two normalized fixed-width unsigned integers in little-endian
order. See README.md for the scale, CLI examples and the interval contract.
"""
import argparse
from contextlib import contextmanager
import fcntl
from hashlib import sha256, shake_256
import json
import os
from pathlib import Path
import shlex
import subprocess
from tempfile import TemporaryDirectory, NamedTemporaryFile

HERE = Path(__file__).resolve().parent
MAX_ROUNDS = 160
GUARD = 256
ERROR = 1 << 194
DEFAULT_LIMIT = 96 * 1024**2
MODES = ("9", "10", "full", "verify")


def build(directory):
    """Build the native engine, with conventional compiler flag overrides."""
    def flags(name, default=""):
        return shlex.split(os.getenv(name, default))

    exe = Path(directory).resolve() / "mean-engine"
    cmd = (flags("CC", "cc") + flags("CPPFLAGS")
           + flags("CFLAGS", "-std=c11 -O3 -Wall -Wextra")
           + [str(HERE / "mean.c")] + flags("LDFLAGS")
           + flags("LDLIBS", "-lgmp") + ["-o", str(exe)])
    subprocess.run(cmd, check=True)
    return exe


def require(condition, message):
    if not condition:
        raise ValueError(message)


def parameters(bits, shift, mode, limit):
    require(2048 <= bits <= 1 << 30 and bits % 256 == 0,
            "bits must be a multiple of 256 in [2048, 2^30]")
    require(0 <= shift <= 1 << 30, "shift outside [0, 2^30]")
    require(mode in MODES and limit > 0, "invalid method or memory limit")


def synthetic(path, bits, seed):
    """Generate normalized operands in bounded chunks, independent of Python RNG."""
    parameters(bits, 0, "9", 1)
    with Path(path).open("wb") as out:
        for operand in (0, 1):
            left = bits // 8
            while left:
                size = min(65536, left)
                tag = f"mean-v1/{seed}/{bits}/{operand}/{left}".encode("ascii")
                buf = bytearray(shake_256(tag).digest(size))
                left -= size
                if not left:
                    buf[-1] |= 128
                out.write(buf)


def digest(path):
    h = sha256()
    with Path(path).open("rb") as stream:
        while True:
            data = stream.read(65536)
            if not data:
                return h.hexdigest()
            h.update(data)


def shift_after(e, rounds):
    for _ in range(rounds):
        e //= 2
        if e == 1:
            e = 0
    return e


def stage(exe, src, dst, *, bits, shift, start, stop, mode, limit):
    """Run one native segment. This low-level function takes trusted state."""
    parameters(bits, shift, mode, limit)
    require(0 <= start <= stop <= MAX_ROUNDS, "invalid iteration range")
    require(src.stat().st_size == bits // 4, "state file width mismatch")
    require(not dst.exists() or not dst.samefile(src), "state overwrite")
    proc = subprocess.run([str(exe), mode, str(bits), str(shift), str(start), str(stop),
                           str(limit), str(src), str(dst)], capture_output=True, text=True)
    if proc.returncode == 75:
        raise MemoryError(proc.stderr.strip())
    if proc.returncode:
        raise RuntimeError(proc.stderr.strip() or f"engine exit {proc.returncode}")
    meta = json.loads(proc.stdout)
    r = meta["round"]
    require(meta["method"] == mode and meta["bits"] == bits and meta["start"] == start,
            "child metadata mismatch")
    require(start <= r <= stop and (r == stop or meta["converged"]),
            "invalid completed round")
    require(meta["shift"] == shift_after(shift, r-start), "wrong exponent at exit")
    require(not meta["converged"] or meta["shift"] == 0, "premature convergence")
    require(meta["tracked_bytes"] <= limit, "child exceeded allocation budget")
    require(dst.stat().st_size == bits // 4, "incomplete state write")
    return meta


def encode(meta):
    return json.dumps(meta, sort_keys=True, separators=(",", ":")).encode("ascii")


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


@contextmanager
def staging(work):
    """Only a file created for this transaction can be discarded on failure."""
    with NamedTemporaryFile(dir=work, prefix=".pending-", delete=False) as tmp:
        name = Path(tmp.name)
    try:
        yield name
    finally:
        if name.exists():
            name.unlink()


def replace(path, target):
    with path.open("rb") as stream:
        os.fsync(stream.fileno())
    os.replace(path, target)
    sync_directory(target.parent)


def commit(work, meta):
    """Any interrupted update leaves the previous active state untouched."""
    with staging(work) as tmp:
        tmp.write_bytes(encode({"state": meta, "sha256": sha256(encode(meta)).hexdigest()}))
        replace(tmp, work / "checkpoint.json")


def initial(job):
    return dict(job=job, slot=None, round=0, shift=job["shift"], converged=False,
                state_sha256=job["input_sha256"])


def checkpoint(work, job, src):
    envelope = json.loads((work / "checkpoint.json").read_bytes())
    require(isinstance(envelope, dict) and set(envelope) == {"state", "sha256"},
            "invalid checkpoint envelope")
    state = envelope["state"]
    require(isinstance(state, dict) and
            set(state) == {"job", "slot", "round", "shift", "converged", "state_sha256"},
            "invalid checkpoint shape")
    require(envelope["sha256"] == sha256(encode(state)).hexdigest(),
            "checkpoint metadata checksum mismatch")
    require(state["job"] == job, "input, precision, exponent or arithmetic family changed")
    if state["slot"] is None:
        require(state == initial(job), "invalid initial checkpoint")
        return state, src
    require(type(state["slot"]) is int and state["slot"] in (0, 1), "invalid checkpoint slot")
    require(type(state["converged"]) is bool, "invalid stop flag")
    r = state["round"]
    require(type(r) is int and 0 <= r <= MAX_ROUNDS, "invalid saved round")
    expected = shift_after(job["shift"], r)
    require(expected == state["shift"], "invalid saved exponent")
    require(not state["converged"] or expected == 0, "invalid completion flag")
    path = work / f"state-{state['slot']}.bin"
    require(path.stat().st_size == job["bits"] // 4, "wrong checkpoint length")
    require(digest(path) == state["state_sha256"], "checkpoint data checksum mismatch")
    return state, path


def materialize(work, path, width):
    """Export the estimate and signed offsets of candidate floors without full-size ints."""
    with path.open("rb") as src, staging(work) as tmp:
        low = int.from_bytes(src.read(GUARD//8), "little")
        with tmp.open("wb") as dst:
            left = (width - GUARD) // 8
            while left:
                data = src.read(min(left, 65536))
                require(data, "short estimate")
                dst.write(data)
                left -= len(data)
        target = work / "estimate.bin"
        replace(tmp, target)
    lo = (low-ERROR) >> GUARD
    hi = (low+ERROR) >> GUARD
    return {"fractional_bits": width-GUARD, "floor_deltas": [lo, hi],
            "floor_certified": lo == hi, "estimate_sha256": digest(target)}


def solve(exe, src, work, *, bits, shift, mode="9", limit=DEFAULT_LIMIT,
          every=8, through=MAX_ROUNDS, resume=False):
    """Advance to at most 'through' total rounds. A finished retry is a no-op."""
    parameters(bits, shift, mode, limit)
    require(1 <= every <= MAX_ROUNDS and 0 <= through <= MAX_ROUNDS,
            "invalid checkpoint period or stop round")
    src, work = Path(src).resolve(), Path(work).resolve()
    require(src.stat().st_size == bits // 4, "wrong input length")
    with src.open("rb") as stream:
        for i in (bits//8-1, bits//4-1):
            stream.seek(i)
            require(stream.read(1)[0] >= 128, "initial mantissas must be in [1/2, 1)")
    job = {"schema": 1, "bits": bits, "shift": shift,
           "family": "full-v1" if mode == "full" else "split-v1",
           "input_sha256": digest(src)}
    if not resume:
        work.mkdir(parents=True, exist_ok=False)
    reports = []
    with (work / "lock").open("a+b") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        if resume:
            state, active = checkpoint(work, job, src)
        else:
            state, active = initial(job), src
            commit(work, state)
        require(through >= state["round"], "cannot rewind a checkpoint")
        while not state["converged"] and (state["slot"] is None or state["round"] < through):
            start = state["round"]
            stop = min(through, start+every)
            slot = 0 if state["slot"] is None else 1-state["slot"]
            target = work / f"state-{slot}.bin"
            with staging(work) as tmp:
                report = stage(exe, active, tmp, bits=bits, shift=state["shift"],
                               start=start, stop=stop, mode=mode, limit=limit)
                new = dict(job=job, slot=slot, round=report["round"],
                           shift=report["shift"], converged=report["converged"],
                           state_sha256=digest(tmp))
                replace(tmp, target)
            commit(work, new)
            active, state = target, new
            reports.append(report)
        info = {"checkpoint": state, "segments": reports}
        if state["converged"]:
            info["result"] = materialize(work, active, bits)
        return info


def integer_interval(a, b, fractional_bits=0, *, engine=None, mode="9", limit=DEFAULT_LIMIT):
    """Enclose floor(2**fractional_bits * AGM(a,b)) for nonnegative integers.

    The endpoints are integers separated by at most one. Pass an engine
    returned by build() to reuse the executable for repeated calls. This
    convenience API returns Python integers and uses temporary storage.
    """
    require(all(type(x) is int and x >= 0 for x in (a,b,fractional_bits)),
            "use nonnegative integer inputs and precision")
    high, low = max(a,b), min(a,b)
    if not low or high == low:
        return low << fractional_bits, low << fractional_bits
    top = high.bit_length()
    shift = top-low.bit_length()
    bits = max(2048, ((top+fractional_bits+GUARD+255)//256)*256)
    parameters(bits, shift, mode, limit)
    require(bits//4 <= limit, "budget too small for the input pair")
    with TemporaryDirectory(prefix="mean-integer-") as tmp:
        exe = build(tmp) if engine is None else Path(engine).resolve()
        src, dst = Path(tmp)/"input", Path(tmp)/"output"
        with src.open("wb") as data:
            for x in (high,low):
                data.write((x << (bits-x.bit_length())).to_bytes(bits//8,"little"))
        result = stage(exe, src, dst, bits=bits, shift=shift, start=0,
                       stop=MAX_ROUNDS, mode=mode, limit=limit)
        require(result["converged"], "mean did not converge")
        with dst.open("rb") as data:
            u = int.from_bytes(data.read(bits//8),"little")
    drop = bits-top-fractional_bits
    return (u-ERROR) >> drop, (u+ERROR) >> drop


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path, help="new directory, or existing with --resume")
    parser.add_argument("--bits", type=int, default=12288)
    parser.add_argument("--shift", type=int, default=257)
    parser.add_argument("--mode", choices=MODES, default="9")
    parser.add_argument("--limit", type=int, default=DEFAULT_LIMIT, help="tracked bytes")
    parser.add_argument("--every", type=int, default=8, help="checkpoint interval")
    parser.add_argument("--through", type=int, default=MAX_ROUNDS, help="absolute last round")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--engine", type=Path, help="prebuilt native engine")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--seed", type=int, default=0, help="synthetic input seed")
    source.add_argument("--input", type=Path, help="two fixed-width little-endian mantissas")
    a = parser.parse_args()
    parameters(a.bits, a.shift, a.mode, a.limit)
    with TemporaryDirectory(prefix="mean-") as tmp:
        exe = a.engine.resolve() if a.engine else build(tmp)
        path = a.input
        if path is None:
            path = Path(tmp) / "input.bin"
            synthetic(path, a.bits, a.seed)
        result = solve(exe, path, a.work, bits=a.bits, shift=a.shift, mode=a.mode,
                       limit=a.limit, every=a.every, through=a.through, resume=a.resume)
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, MemoryError, OSError) as exc:
        raise SystemExit(str(exc))
