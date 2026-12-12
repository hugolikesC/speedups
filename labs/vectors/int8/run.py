"""Checks and a small repeatable, single-threaded dot-product benchmark."""
import argparse
import ctypes as ct
import math
import platform
import random
import statistics
import struct
import time

if __package__:
    from .search import BACKENDS, Int8Index, load, pack
else:
    from search import BACKENDS, Int8Index, load, pack

clock = time.perf_counter_ns


def oracle(data, d, query):
    """Independent full sort using signed struct decoding and Python integers."""
    fmt = f'{d}b'
    q = struct.unpack(fmt, query)
    scores = [(i, sum(a*b for a, b in zip(row, q)))
              for i, row in enumerate(struct.iter_unpack(fmt, data))]
    return sorted(scores, key=lambda pair: (-pair[1], pair[0]))


def rejects(fn):
    try:
        fn()
    except (ValueError, TypeError, OverflowError):
        return
    raise AssertionError('expected rejection')


def check():
    rng = random.Random(3401)
    cases = 0

    def compare(data, d, query, ks):
        nonlocal cases
        gold = oracle(data, d, query)
        for backend in BACKENDS:
            obj = Int8Index.from_packed(data, d, backend=backend)
            for k in ks:
                assert obj.search(query, k) == gold[:k], (backend, d, k)
                cases += 1

    # All 65,536 products, sign extension, zero queries and order ties.
    for x in range(256):
        compare(bytes(range(256)), 1, bytes([x]), [256])
    # Deliberately unaligned rows and tails, tied scores at the cutoff.
    for d in [2, 3, 7, 8, 15, 16, 17, 31, 32, 33, 47, 48, 49, 63, 64, 65,
              79, 80, 95, 127, 128, 129, 255, 256, 257, 384, 511, 768, 1536]:
        q = rng.randbytes(d)
        rows = rng.randbytes(31*d) + (q + bytes(d))*3
        for query in (q, bytes(d), rng.randbytes(d)):
            compare(rows, d, query, [0, 1, 2, 3, 10, 16, 32, 37, 39])
    for d in range(16, 32):
        compare(rng.randbytes(13*d), d, rng.randbytes(d), [1, 5, 9])
    batches = 0
    for d in (1, 15, *range(16, 32), 64, 127, 384, 1536):
        rows = rng.randbytes(11*d)+bytes(2*d)
        qs = [rng.randbytes(d) for _ in range(8)]+[bytes(d)]
        full = [oracle(rows, d, q) for q in qs]
        index = Int8Index.from_packed(rows, d)
        for nq in (0, 1, 3, 4, 5, 7, 8, 9):
            for k in (0, 1, 2, 3, 8, 13, 15):
                target = [g[:k] for g in full[:nq]]
                for group in (False, True):
                    assert index.search_many(qs[:nq], k, grouped=group) == target
                    batches += 1
    # Explicit worst cases over both portable and SDOT reduction boundaries.
    wide = 0
    for d in (65535, 65536, 65537, 131071, 131072, 131073,
              262143, 262144, 262145, 524287, 524288, 524319):
        q = b'\x80'*d
        rows = b'\x7f'*d + q + bytes(d) + q
        gold = [(1, 16384*d), (3, 16384*d), (2, 0), (0, -16256*d)]
        for backend in BACKENDS:
            idx = Int8Index.from_packed(rows, d, backend=backend)
            assert idx.search(q) == gold
            # k=1 leaves four candidates for the grouped path.
            grouped = Int8Index.from_packed(bytes(d)+rows, d, backend=backend)
            assert grouped.search(q, 1) == [(2, 16384*d)]
            wide += 2
            if backend == 'native':
                got = grouped.search_many([q, b'\x7f'*d, bytes(d), q], 1)
                assert got == [[(2, 16384*d)], [(1, 16129*d)], [(0, 0)], [(2, 16384*d)]]
                wide += 1
    # Mixed signs over more than one chunk and an odd tail.
    d = 262177
    compare(rng.randbytes(3*d), d, rng.randbytes(d), [1, 3])
    # Exact binary grids, including subnormals and large integers.
    for e in (-1074, -40, -3, 0, 8, 1000):
        grid = [math.ldexp(v, e) for v in range(-128, 128)]
        assert pack(grid, exponent=e) == struct.pack('256b', *range(-128, 128))
    assert pack([1 << 1001], exponent=1000) == b'\x02'
    raw = bytes(range(256))
    assert pack(memoryview(raw).cast('b')[::2]) == raw[::2]
    assert pack(list(range(-128, 128))) == struct.pack('256b', *range(-128, 128))
    assert pack([1.0, -2.0]) == b'\x01\xfe'
    idx = Int8Index([[1.5, -0.25], [0.25, 0]], exponent=-2)
    assert idx.search([0.25, -0.5]) == [(0, 8), (1, 1)]
    assert Int8Index.from_packed(b'', 3).search([1, 2, 3]) == []
    assert idx.search_many([[0.25, -0.5]]*4, k=1) == [[(0, 8)]]*4
    for x in (0.1, math.nan, math.inf, -math.inf, -129, 128, (1 << 60)+1):
        rejects(lambda: pack([x]))
    for bad in (lambda: pack([(1 << 70)+1], exponent=70),
                lambda: pack([0], exponent=1024),
                lambda: Int8Index([[1], [1, 2]]), lambda: Int8Index([[]]),
                lambda: Int8Index.from_packed(b'abc', 2),
                lambda: Int8Index.from_packed(bytearray(2), 2),
                lambda: Int8Index.from_packed(b'', 1 << 49),
                lambda: idx.search([0]), lambda: idx.search([0, 0], -1),
                lambda: idx.search([0, 0], 1.5),
                lambda: idx.search_many([[1], [0, 0], [1]]),
                lambda: idx.search_many([], k=-1)):
        rejects(bad)
    # Invalid C shapes must fail even for k=0, without touching data.
    top = load().i8_topk
    assert top(None, 1, 0, None, 0, None) == -1
    assert top(None, 2, 2, None, 1, None) == -1
    assert top(None, 0, 1, None, 1, None) == -1
    assert top(None, ct.c_size_t(-1).value, 2, None, 0, None) == -1
    batch = load().i8_batch
    assert batch(None, 1, 2, None, ct.c_size_t(-1).value, 0, None, 1) == -1
    assert batch(None, 1, 1, None, 0, 1, None, 1) == 0
    if ct.sizeof(ct.c_size_t) >= 8:
        assert top(None, 1, 1 << 49, None, 0, None) == -1
        assert top(None, 1, (1 << 49)-1, None, 0, None) == 0
    print(f'PASS full-sort comparisons={cases} batch comparisons={batches} wide-boundary checks={wide} '
          'grid and argument checks=passed')


def bench():
    rng = random.Random(233)
    rounds, batch, k = 7, 4, 10
    print(f'k={k} queries/round={batch} rounds={rounds} median us/query '
          '(Python search including stable result materialization)')
    # A separate small input measures conversion from boxed Python ints.
    ints = [list(memoryview(rng.randbytes(384)).cast('b')) for _ in range(128)]
    t = clock()
    small = Int8Index(ints)
    int_ms = (clock()-t)*1e-6
    print(f'n=128 d=384 Python_int_build_ms={int_ms:.3f}')
    del ints, small
    rng = random.Random(233)
    for n, d in ((128, 384), (2048, 127), (4096, 384), (2048, 1536)):
        data = rng.randbytes(n*d)
        qs = [rng.randbytes(d) for _ in range(batch)]
        # Measure construction from a signed integer view and from packed data.
        signed = memoryview(data).cast('b')
        t = clock()
        coded = Int8Index(signed[i:i+d] for i in range(0, len(data), d))
        pack_ms = (clock()-t)*1e-6
        t = clock()
        idx = Int8Index.from_packed(data, d)
        bind_us = (clock()-t)*1e-3
        objects = {b: Int8Index.from_packed(data, d, backend=b) for b in BACKENDS}
        gold = [idx.search(q, k) for q in qs]
        assert coded.search(qs[0], k) == gold[0]
        modes = {b: (lambda obj=o: [obj.search(q, k) for q in qs]) for b, o in objects.items()}
        modes['loop'] = lambda: idx.search_many(qs, k, grouped=False)
        modes['tile'] = lambda: idx.search_many(qs, k)
        for run in modes.values():
            assert run() == gold
        del coded
        timings = {name: [] for name in modes}
        order = list(modes)
        for i in range(rounds):
            j = i % len(order)
            for name in order[j:]+order[:j]:
                run = modes[name]
                t = clock()
                result = run()
                elapsed = clock()-t
                assert result == gold
                timings[name].append(elapsed/(batch*1000))
        med = {b: statistics.median(ts) for b, ts in timings.items()}
        print(f'n={n} d={d} bytes={len(data)} signed_rows_build_ms={pack_ms:.3f} '
              f'packed_bind_us={bind_us:.2f} scalar_us={med["scalar"]:.2f} '
              f'portable_us={med["portable"]:.2f} native_us={med["native"]:.2f} '
              f'scalar/native={med["scalar"]/med["native"]:.2f}x '
              f'portable/native={med["portable"]/med["native"]:.2f}x '
              f'loop_us={med["loop"]:.2f} tile_us={med["tile"]:.2f} '
              f'native/tile={med["native"]/med["tile"]:.2f}x '
              f'loop/tile={med["loop"]/med["tile"]:.2f}x')


def main():
    if not __debug__:
        raise RuntimeError('assertions must be enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--check-only', action='store_true')
    modes.add_argument('--bench-only', action='store_true')
    opts = parser.parse_args()
    t = clock()
    dll = load()
    ms = (clock()-t)*1e-6
    print(f'arch={platform.machine()} backend={dll.i8_backend().decode()} '
          f'compile_load_ms={ms:.2f}')
    if not opts.bench_only:
        check()
    if not opts.check_only:
        bench()


if __name__ == '__main__':
    main()
