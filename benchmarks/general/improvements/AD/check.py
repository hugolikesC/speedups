"""Differential checks for two previously inspected local source modules."""

import importlib.util
import sys

from improved import improved


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def oracle(payload):
    op, data, low, high = payload
    if op == "cycles":
        result = []
        first = None
        total = 0
        for i in range(len(data) // 2):
            if low <= data[i * 2] <= high:
                if first is None:
                    first = i
                total += data[i * 2 + 1]
            elif first is not None:
                result.append((first, i, total))
                first = None
                total = 0
        if first is not None:
            result.append((first, len(data) // 2, total))
        return tuple(result)
    width, offset = (4, 3) if op == "clear" else (8, 4)
    out = bytearray()
    for start in range(0, len(data), width):
        row = data[start:start + width]
        hit = low <= row[offset] <= high
        if op == "clear":
            out.extend(bytes(4) if hit else row)
        elif hit:
            out.extend(row)
    return bytes(out)


def exact(actual, expected):
    if type(actual) is not type(expected) or actual != expected:
        return False
    if type(expected) is tuple:
        return all(exact(a, e) for a, e in zip(actual, expected))
    return True


def pack(op, column, low, high):
    if op == "clear":
        records = bytearray(b"\x00\xff\x7f\0" * len(column))
        records[3::4] = column
        records[0::4] = bytes(i % 251 for i in range(len(column)))
    elif op == "orders":
        # Include repeated records and high bits in the native words.
        records = bytearray(b"\x80\xff\0\x01\0\x80\x7f\xff" * len(column))
        records[4::8] = column
        records[3::8] = bytes((i * 13) % 31 for i in range(len(column)))
    else:
        records = bytearray(b"\0\xff" * len(column))
        records[::2] = column
    return op, bytes(records), low, high


def controlled(op, keep):
    # One means a surviving pixel, emitted record or active sample.
    values = (90, 210) if op == "clear" else (210, 90)
    return pack(op, bytes(values[x] for x in keep), 80, 90)


def edges():
    yes, no = b"\1", b"\0"
    noisy = b"\1\0\1\1\0\0\1\0" * 512
    for op in ("clear", "orders", "cycles"):
        for n in range(7):
            for mask in range(1 << n):
                keep = bytes((mask >> i) & 1 for i in range(n))
                yield f"{op}-small-{n}-{mask}", controlled(op, keep)
        for low, high in ((0, 0), (255, 255), (0, 255), (127, 127), (0, 254),
                          (1, 255), (17, 240), (73, 170)):
            column = bytes(range(256)) + bytes(range(255, -1, -1))
            yield f"{op}-bounds-{low}-{high}", pack(op, column, low, high)
        yield f"{op}-empty-wide", (op, b"", 0, 255)
        yield f"{op}-quiet-prefix", controlled(op, yes*2048 + no*2048 + noisy + yes*2048)
        yield f"{op}-noisy-prefix", controlled(op, noisy + yes*6000 + no*2000)
        # Too sparse to justify the dense fallback. Unequal gaps also make
        # the periodic probe do extra work without removing any runs.
        yield f"{op}-gappy", controlled(op, (yes + no*96 + yes + no*127)*40)
        yield f"{op}-cut", controlled(op, no*17 + noisy[:-1] + yes*281 + no*70)
        yield f"{op}-mixed-tail", controlled(op, no*27 + noisy*2 + noisy[:377])
        # Five interleaved channels with one channel kept at a constant phase.
        yield f"{op}-phase", controlled(op, (yes + no*4)*800)
        for step in (2, 3, 5, 7):
            strip = (yes + no*(step - 1)) * (8400 // step)
            yield f"{op}-stride-{step}", controlled(op, no*3 + strip + yes)
            altered = strip[:4095] + bytes([1 - strip[4095]]) + strip[4096:]
            yield f"{op}-broken-{step}", controlled(op, altered)
        for n in (63, 64, 65, 4095, 4096, 4097):
            yield f"{op}-seam-{n}", controlled(op, (noisy*2)[:n])
    for n in (1, 2, 255, 256, 257, 511, 512, 513, 1025, 4097):
        yield f"energy-{n}", ("cycles", b"\xff\xff"*n, 0, 255)
        yield f"energy-offset-{n}", controlled("cycles", no*2 + yes*n + no + yes*n)
    yield "clear-all-zero", ("clear", bytes(2048), 0, 0)
    yield "orders-all-bits", ("orders", b"\xff"*8192, 255, 255)
    yield "clear-black-tail", ("clear", b"\xff\xff\xff\0\0\0\0\xff"*139, 0, 0)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Expected original and rival Python source arguments")
    original = load("original", sys.argv[1])
    rival = load("rival", sys.argv[2])
    methods = (original.direct, original.strong, original.optimized,
               rival.competitor, improved)
    saved = []
    failures = []
    checks = 0

    def check(label, payload, retain=False):
        nonlocal checks
        expected = oracle(payload)
        for function in methods:
            checks += 1
            try:
                value = function(payload)
                if not exact(value, expected):
                    failures.append((label, function.__name__, "value or type"))
                if retain:
                    saved.append((label, function.__name__, value, expected))
            except Exception as error:
                failures.append((label, function.__name__, type(error).__name__))

    for seed in (1, 2):
        for name, payload in original.cases(seed).items():
            check(f"{seed}-{name}", payload, True)
            op, data, low, high = payload
            offset, width = {"clear": (3, 4), "orders": (4, 8), "cycles": (0, 2)}[op]
            hits = bytes(low <= v <= high for v in data[offset::width])
            print(seed, name, "records", len(hits), "selected", hits.count(1),
                  "selected_runs", hits.startswith(b"\1") + hits.count(b"\0\1"))
            if op == "cycles":
                spans = oracle(payload)
                print("  singleton_cycles", sum(b == a+1 for a, b, _ in spans),
                      "bounded_reductions", sum((b-a+255)//256
                                                for a, b, _ in spans if b > a+1))
    edge_count = 0
    for label, payload in edges():
        edge_count += 1
        check(label, payload)
    for label, name, value, expected in saved:
        if not exact(value, expected):
            failures.append((label, name, "saved reply"))
    print("extra_jobs", edge_count, "method_calls", checks, "saved_rechecks", len(saved))
    print("failures", len(failures))
    for failure in failures:
        print(*failure)
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
