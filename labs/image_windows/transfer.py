"""Choose when to build native rectangular byte filters, then reuse the library."""
from __future__ import annotations

import argparse
from contextlib import ExitStack, contextmanager
from hashlib import shake_256
import json
from pathlib import Path
from platform import machine, python_implementation, python_version
from random import Random
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

if __package__:
    from .native import NativeU8, build, compiler, temporary_backend
    from .windows import Planes, _valid_u8, packed_u8
else:
    from native import NativeU8, build, compiler, temporary_backend
    from windows import Planes, _valid_u8, packed_u8


# Prior build + load from timings.json. No times from the new jobs enter decisions.
SETUP_NS = 258_923_375 + 223_261_666


def forecast(rows, cols, h, w, queries):
    """Return a native method and an estimated total saving in nanoseconds."""
    if w == h == 1:
        return "blocks", 0
    # Include repeated input rows at tile boundaries in packed_u8.
    step = max(h, 65536 // cols - h + 1)
    pixels = cols * (rows + (h-1) * ((rows-h) // step))
    passes = (h-1).bit_length() + (w-1).bit_length()
    python_ns = 5 * pixels * (4 + passes)
    native_ns = 5000 + rows*cols // 2
    method = "blocks" if w <= 3 or 16*(cols-w+1) <= cols else "doubling"
    return method, queries * max(0, python_ns - native_ns)


def _apply(method, backend, frames, dims):
    if method == "packed":
        return [packed_u8(frame, *dims) for frame in frames]
    return [backend.apply(frame, *dims, method=method) for frame in frames]


class WindowSession:
    """Use a lazy backend supplier for known-size batches of independent images."""

    def __init__(self, acquire=None, setup_ns=SETUP_NS, *, backend=None):
        if type(setup_ns) is not int or setup_ns < 0:
            raise ValueError("expected a nonnegative setup estimate in nanoseconds")
        self.acquire = acquire
        self.remaining = setup_ns
        self.backend = backend
        self.method = None

    def apply(self, frames, rows, cols, height, width):
        """Return both valid-window planes for each frame, in order."""
        dims = rows, cols, height, width
        def snapshot(frame):
            _valid_u8(frame, *dims)
            return bytes(frame)  # a producer may refill a single bytearray
        frames = tuple(map(snapshot, frames))
        if not frames:
            return []
        method, saving = forecast(*dims, len(frames))
        if not saving:
            method = "packed"
        elif self.backend is None:
            if self.acquire is not None and saving >= self.remaining:
                self.backend = self.acquire()
                self.acquire = None
            else:
                self.remaining = max(0, self.remaining - saving)
            if self.backend is None:
                method = "packed"
        self.method = method
        return _apply(method, self.backend, frames, dims)


@contextmanager
def automatic(setup_ns=SETUP_NS):
    """Compile at most once, only if needed. Without a compiler, stay in Python."""
    with ExitStack() as stack:
        def acquire():
            return stack.enter_context(temporary_backend()) if compiler() else None
        yield WindowSession(acquire, setup_ns)


# An independent oracle. One lane per intensity stores a count, without carries.
def _histogram(data, rows, cols, h, w):
    bits = (h*w).bit_length()
    tokens = [1 << (v*bits) for v in range(256)]
    columns = [0] * cols
    for p in range(0, h*cols, cols):
        columns = [s + tokens[x] for s, x in zip(columns, data[p:p+cols])]
    lo, hi = bytearray(), bytearray()
    for y in range(rows-h+1):
        if y:
            p = (y-1)*cols
            q = p + h*cols
            columns = [s - tokens[x] + tokens[z] for s, x, z in
                       zip(columns, data[p:p+cols], data[q:q+cols])]
        total = sum(columns[:w])
        for x in range(cols-w+1):
            if x:
                total += columns[x+w-1] - columns[x-1]
            lo.append(((total & -total).bit_length() - 1) // bits)
            hi.append((total.bit_length() - 1) // bits)
    return Planes(rows-h+1, cols-w+1, bytes(lo), bytes(hi))


# label, image height and width, window height and width, exposure count
JOBS = (
    ("icon", 40, 40, 3, 3, 1),
    ("identity", 96, 160, 1, 1, 32),
    ("thermal", 120, 160, 4, 8, 8),
    ("stripe", 48, 960, 1, 81, 6),
    ("column", 288, 128, 41, 1, 6),
    ("preview", 240, 320, 17, 17, 16),
    ("single", 384, 640, 63, 63, 1),
    ("borderline", 384, 640, 63, 63, 13),
    ("sequence", 384, 640, 63, 63, 24),
    ("wide", 448, 704, 33, 97, 24),
    ("profile", 128, 512, 9, 497, 8),
    ("thumbnail", 64, 80, 2, 2, 3),
)


def _images(job):
    name, rows, cols, h, w, count = job
    stride = cols + 3*(count-1)
    noise = shake_256(name.encode("ascii")).digest(rows*stride)
    # Structured gradients keep even large-window extrema nonconstant.
    base = bytes(24 + 119*x//stride + 72*y//rows + 8*(x % 67 == 0)
                 + (noise[y*stride+x] & 15) for y in range(rows) for x in range(stride))
    ref = _histogram(base, rows, stride, h, w)
    frames, answers = [], []
    for i in range(count):
        # All valid windows in a crop also occur in the full panorama.
        # Nondecreasing tone maps commute with both extrema, including clipping.
        shift = 80*i//(count-1)-40 if count > 1 else 0
        table = bytes(min(255, max(0, v + shift)) for v in range(256))
        def crop(data, step, width):
            return b"".join(data[p:p+width] for p in range(3*i, len(data), step)).translate(table)
        frames.append(crop(base, stride, cols))
        result = [crop(p, ref.cols, cols-w+1) for p in ref[2:]]
        answers.append(Planes(ref.rows, cols-w+1, *result))
    return frames, answers


def _timed(call, expected):
    start = perf_counter_ns()
    actual = call()
    elapsed = perf_counter_ns() - start
    if actual != expected:
        raise AssertionError("valid-window planes disagree")
    return elapsed


def _break_even(fee, savings, queries):
    return (fee*queries) // savings + 1 if savings > 0 else None


def measure(rounds=5):
    """Compare three sessions and separate warm trials on identical inputs."""
    if type(rounds) is not int or rounds < 1:
        raise ValueError("rounds must be positive")
    setup, reports = {}, []
    rng = Random(411)
    with TemporaryDirectory() as tmp:
        def load(label):
            t0 = perf_counter_ns()
            target = build(Path(tmp) / (label + ".so"))
            t1 = perf_counter_ns()
            backend = NativeU8(target)
            t2 = perf_counter_ns()
            setup[label] = dict(compile_ns=t1-t0, load_ns=t2-t1)
            return backend

        sessions = {"python": WindowSession(),
                    "eager": WindowSession(lambda: load("eager"), 0),
                    "deferred": WindowSession(lambda: load("deferred"))}
        for job in JOBS:
            label, *dims, count = job
            frames, expected = _images(job)
            native, saving = forecast(*dims, count)
            live, decisions = {}, {}
            order = list(sessions)
            rng.shuffle(order)
            for policy in order:
                session = sessions[policy]
                live[policy] = _timed(lambda: session.apply(frames, *dims), expected)
                decisions[policy] = session.method

            # The eager session already built its own library. A separate
            # deferred build occurs only when the cumulative forecast pays.
            backend = sessions["eager"].backend
            r, c, h, w = dims
            names = ["packed", "blocks", "doubling", "separable"]
            if (r-h+1)*(c-w+1)*h*w*count <= 4_000_000:
                names.append("direct")
            samples = {k: [] for k in names}
            loops = {}
            for rep in range(rounds+1):
                rng.shuffle(names)
                for name in names:
                    fn = lambda: _apply(name, backend, frames, dims)
                    if not rep:
                        warmup = _timed(fn, expected)
                        loops[name] = min(32, max(1, 200_000 // max(1, warmup)))
                    else:
                        batch = loops[name]
                        total = sum(_timed(fn, expected) for _ in range(batch))
                        samples[name].append(total // batch)
            med = {k: int(median(v)) for k, v in samples.items()}
            reports.append(dict(name=label, shape=dims, queries=count,
                                first_levels=[len(set(v)) for v in expected[0][2:]],
                                forecast_ns=saving, native=native,
                                fresh=native if saving >= SETUP_NS else "packed",
                                live=decisions, live_ns=live, loops=loops,
                                wall_ns=samples, median_ns=med))
            del frames, expected

    # Isolated batch costs are estimates. Charge the same measured eager
    # setup to each hypothetical fresh native session for a fair comparison.
    fee = sum(setup["eager"].values())
    for job in reports:
        med = job["median_ns"]
        native = med[job["native"]]
        delta = med["packed"] - native
        n = job["queries"]
        job.update(fresh_payback=_break_even(fee, delta, n),
                   load_payback=_break_even(setup["eager"]["load_ns"], delta, n),
                   fresh_estimate_ns=med["packed"] if job["fresh"] == "packed" else fee + native)
    total = {k: sum(j["live_ns"][k] for j in reports) for k in sessions}
    same_fee = {k: total[k] - sum(setup[k].values()) + fee for k in setup}
    return dict(runtime=[python_implementation(), python_version(), machine()],
                rounds=rounds, prior_ns=SETUP_NS, setup=setup, live_ns=total,
                equal_fee_estimate_ns=same_fee, jobs=reports)


def check():
    """Check the reference and the decision boundary without a C compiler."""
    tested = 0
    for r in range(1, 7):
        for c in range(1, 8):
            data = shake_256(bytes([r, c])).digest(r*c)
            for h in range(1, r+1):
                for w in range(1, c+1):
                    blocks = [b"".join(data[i*c+x:i*c+x+w] for i in range(y, y+h))
                              for y in range(r-h+1) for x in range(c-w+1)]
                    ref = Planes(r-h+1, c-w+1, bytes(map(min, blocks)), bytes(map(max, blocks)))
                    if _histogram(data, r, c, h, w) != ref:
                        raise AssertionError("histogram mismatch")
                    tested += 1
    dims = 24, 40, 3, 5
    frames, expected = _images(("test", *dims, 5))
    fee = forecast(*dims, 2)[1]
    calls = []
    session = WindowSession(lambda: calls.append(1), fee)
    for i, frame in enumerate(frames):
        if session.apply(iter([frame]), *dims) != [expected[i]] or len(calls) != int(i > 0):
            raise AssertionError("acquisition or crop mismatch")
    def recycled():
        buf = bytearray()
        for frame in frames:
            buf[:] = frame
            yield buf
    if WindowSession().apply(recycled(), *dims) != expected:
        raise AssertionError("mutable buffer boundary")
    # A successful acquisition must occur before the crossing batch, exactly
    # once. Check method forwarding without requiring a compiler.
    methods = []
    class Backend:
        def apply(self, frame, *shape, method):
            methods.append(method)
            return packed_u8(frame, *shape)

    def acquire():
        calls.append(1)
        return Backend()

    calls.clear()
    session = WindowSession(acquire, fee)
    try:
        session.apply([frames[0], b""], *dims)
    except ValueError:
        pass
    else:
        raise AssertionError("invalid buffer accepted")
    if calls or session.remaining != fee:
        raise AssertionError("invalid batch changed the acquisition decision")
    for a, b in ((0, 1), (1, 4), (4, 5)):
        if session.apply(frames[a:b], *dims) != expected[a:b]:
            raise AssertionError("batch order or output mismatch")
    for h, w in ((1, 1), (2, 2), (5, 39)):
        d = 24, 40, h, w
        if session.apply([frames[0]], *d) != [_histogram(frames[0], *d)]:
            raise AssertionError("shape change mismatch")
    if calls != [1] or methods != ["doubling"] * 4 + ["blocks"] * 2:
        raise AssertionError("native selection or reuse mismatch")
    print(f"Passed {tested} histogram checks, batch validation and lazy loading")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rounds", type=int, default=5)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--check", action="store_true", help="quick tests without compilation")
    args = parser.parse_args()
    if args.check:
        return check()
    if args.rounds < 1:
        parser.error("rounds must be positive")
    report = measure(args.rounds)
    if args.json:
        print(json.dumps(report, indent=2))
        return
    for label, parts in report["setup"].items():
        print(label, "setup ms", {k[:-3]: round(v/1e6, 2) for k, v in parts.items()})
    print("Warm batch medians in ms. Payback is an estimated number of frames.")
    print("Job           N    packed  separable    blocks  doubling   deferred  payback")
    for job in report["jobs"]:
        times = [job["median_ns"][k]/1e6 for k in ("packed", "separable", "blocks", "doubling")]
        print(f"{job['name']:12} {job['queries']:2}", *(f"{v:9.3f}" for v in times),
              f"{job['live']['deferred']:11} {str(job['fresh_payback']):>6}")
    print("Live sequence ms", {k: round(v/1e6, 2) for k, v in report["live_ns"].items()})
    print("Same setup estimate ms",
          {k: round(v/1e6, 2) for k, v in report["equal_fee_estimate_ns"].items()})


if __name__ == "__main__":
    main()
