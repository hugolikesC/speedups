"""Compare exact validation of successive departure boards. Python 3.10+."""

import argparse
import json
from functools import lru_cache
from random import Random
from statistics import median
from time import process_time_ns as clock

if __package__:
    from .benchmarks import prepare_reusing_decoder
    from .differential import oracle
    from .engine import Validator
else:
    from benchmarks import prepare_reusing_decoder
    from differential import oracle
    from engine import Validator


N, BLOCK, TRAIN, FRAMES = 256, 16, 8, 32
FIELDS = {
    "trip": dict(type="string", minLength=1, maxLength=12),
    "to": dict(type="string", minLength=1, maxLength=40),
    "platform": dict(type="integer", minimum=1, maximum=32),
    "eta_s": dict(type="integer", minimum=0, maximum=7200),
    "live": dict(type="boolean"),
    "note": dict(type="string", maxLength=64),
}
ITEM = dict(type="object", properties=FIELDS, required=list(FIELDS), additionalProperties=False)
BOARD = dict(type="array", minItems=N, maxItems=N, items=ITEM)
LIMIT = 1 << 20


class Rolling:
    """A fixed-length array of closed, flat objects, with transactional updates."""

    def __init__(self):
        self.full = prepare_reusing_decoder(BOARD)
        self.item = prepare_reusing_decoder(ITEM)
        self.blocks = [(b"", (b"",) * min(BLOCK, N-i)) for i in range(0, N, BLOCK)]
        self.checked = self.fallbacks = 0

    def __call__(self, data):
        if type(data) is not bytes or len(data) > LIMIT:
            return False
        if self._probe(data):
            return True
        self.fallbacks += 1
        return self.full(data)

    def _probe(self, data):
        if not data.startswith(b"[") or not data.endswith(b"]"):
            return False
        pos = 1
        edits = []
        for i, (block, old) in enumerate(self.blocks):
            if block and data.startswith(block, pos):
                pos += len(block)
                continue
            parts = []
            for j, token in enumerate(old):
                if not token or not data.startswith(token, pos):
                    last = i*BLOCK + j == N-1
                    end = data.find(b"}]" if last else b"},", pos)
                    # A separator inside a string can only cause a retry.
                    if end < 0 or not self.item(data[pos:end+1]):
                        return False
                    token = data[pos:end+2]
                    self.checked += 1
                parts.append(token)
                pos += len(token)
            edits.append((i, (b"".join(parts), tuple(parts))))
        if pos != len(data):
            return False
        for i, replacement in edits:
            self.blocks[i] = replacement
        return True


class Backoff(Rolling):
    """After a dense update, directly decode six frames before probing again."""

    def __init__(self):
        super().__init__()
        self.skip = 0
        self.current = False

    def __call__(self, data):
        if self.skip:
            self.skip -= 1
            return type(data) is bytes and self.full(data)
        before, failures = self.checked, self.fallbacks
        answer = super().__call__(data)
        committed = answer and failures == self.fallbacks
        if committed and self.current and self.checked - before > N//2:
            self.skip = 6
        # After skipping, rebuild the reference before measuring churn.
        self.current = committed and not self.skip
        return answer


def memo_parts():
    """Optimized control. Split once in native code and memoize entire entries."""
    full = prepare_reusing_decoder(BOARD)
    item = prepare_reusing_decoder(ITEM)
    known = lru_cache(maxsize=2*N)(lambda body: item(b"{" + body + b"}"))

    def validate(data):
        if type(data) is not bytes or len(data) > LIMIT:
            return False
        if data.startswith(b"[{") and data.endswith(b"}]"):
            pieces = data[2:-2].split(b"},{", N)
            if len(pieces) == N and all(known(piece) for piece in pieces):
                return True
        return full(data)

    return validate


METHODS = {
    "decoder": lambda: prepare_reusing_decoder(BOARD),
    "adaptive": lambda: Validator(BOARD).validate,
    "memo_parts": memo_parts,
    "rolling": Rolling,
}


def trip(i, rev):
    data = dict(trip=f"R{i:04}", to=("Parc", "Île Verte", "Hafen", "駅前")[i % 4],
                platform=1+(i+rev) % 28, eta_s=i+127*rev, live=(i+rev) % 5 != 0,
                note=("", "Boarding", 'Use gate "B"', "Delayed by 3 min")[rev % 4])
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()


def churn(style, t):
    if type(style) is int:
        return style
    if style in ("dense-first", "sparse-first"):
        return N if (style == "dense-first") == (t < FRAMES//2) else 2
    return N if style == "replace" else 2


def frames(style):
    entries = [trip(i, 0) for i in range(N)]
    order = list(range(N))
    Random(761).shuffle(order)
    rng = Random(8937)
    for t in range(FRAMES):
        if t:
            if style == "fixed":
                changed = (4, N-2)
            elif style == "cumulative":
                changed = order[2*t-2:2*t]
            else:
                changed = rng.sample(range(N), churn(style, t))
            for i in changed:
                entries[i] = trip(i, t)
        yield b"[" + b",".join(entries) + b"]"


def check(rows):
    first, second, third = rows[:3]
    # Exercise variable widths, escaped keys, delimiter lookalikes, failed
    # late edits followed by valid changes, count errors and malformed UTF-8.
    key = b'"eta_s":0'
    valid = [first.replace(key, b'"eta_s":10e-1', 1),
             first.replace(b'Parc', b'Parc},{annex', 1), b" \t" + second + b"\n",
             second.replace(b'},{', b'} , {', 1)]
    invalid = [b"x"+third[1:], third[:-1], second+b"0", second[:-1]+b","+trip(1, 7)+b"]",
               first.replace(b'Parc', b'\\ud800', 1), first.replace(b'Parc', b'\xff', 1),
               second.replace(b'"trip"', b'"tr\\u0069p":"X","trip"', 1),
               third[:third.rfind(b'"note":')]+b'"note":0}]']
    invalid.extend(first.replace(key, b'"eta_s":'+v, 1)
                   for v in (b"-1", b"true", b"7201", b"1.01", b"NaN", b"1e10001"))
    probes = rows[:3] + valid + invalid + rows[3:]
    expected = [True]*(3+len(valid)) + [False]*len(invalid) + [True]*(len(rows)-3)
    if [oracle(BOARD, row) for row in probes] != expected:
        raise AssertionError("independent oracle disagrees with generated cases")
    for name, make in METHODS.items():
        run = make()
        for i, (row, wanted) in enumerate(zip(probes, expected)):
            before = run.blocks.copy() if isinstance(run, Rolling) and not wanted else None
            if run(row) is not wanted:
                raise AssertionError((name, i, wanted))
            if before is not None and run.blocks != before:
                raise AssertionError("failed frame modified the reference")
    return len(probes)


def measure(style, rows):
    if len(set(rows)) != FRAMES:
        raise AssertionError("duplicate board")
    rng = Random(1024)
    samples = {key: [] for key in METHODS}
    for _ in range(5):
        order = list(METHODS)
        rng.shuffle(order)
        for name in order:
            batch = [memoryview(row).tobytes() for row in rows]
            start = clock()
            run = METHODS[name]()
            built = clock()
            early = [run(data) for data in batch[:TRAIN]]
            warm = clock()
            later = [run(data) for data in batch[TRAIN:]]
            end = clock()
            if any(x is not True for x in early+later):
                raise AssertionError((style, name))
            samples[name].append((built-start, warm-start, end-warm, end-start))
            if name == "adaptive":
                info = run.__self__.info()
            if name == "rolling":
                checked, retries = run.checked, run.fallbacks
                changes = sum(churn(style, t) for t in range(1, FRAMES))
                if retries or checked != N+changes:
                    raise AssertionError("unexpected record reuse")
            del run
    if info["hits"]:
        raise AssertionError("unexpected full-board repetition")
    print(style, "bytes", sum(map(len, rows)), "adaptive full/layout/exact",
          info["full"], info["layout_hits"], info["hits"], "rolling checked/retried", checked, retries)
    for name, times in samples.items():
        setup, cold, warm, total = map(median, zip(*times))
        print(f"  {name:11} {setup/1e3:9.2f} {cold/1e6:10.3f} {warm/1e6:10.3f} {total/1e6:10.3f}")


if __name__ == "__main__":
    print("Five randomized CPU medians. Method, setup µs, first 8 ms, next 24 ms, total ms")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sweep", action="store_true", help="vary changes per frame and test backoff")
    cases = ("fixed", "cumulative", "replace")
    if parser.parse_args().sweep:
        METHODS["backoff"] = Backoff
        cases = (2, 16, 64, 96, 128, 160, 192, 256, "dense-first", "sparse-first")
    for case in cases:
        boards = list(frames(case))
        print(check(boards), "oracle cases per method")
        measure(case, boards)
