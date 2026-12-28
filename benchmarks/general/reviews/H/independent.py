"""Stable selection of packed one-byte fields. Run this file for checks and counts."""

from itertools import chain, compress


def _plan(flags, k, mixed=False):
    """Each pair holds a base and either local offset bytes or a run end."""
    n = len(flags)
    if n == 256:
        return [(0, bytes(compress(range(256), flags)))], n, n, k, 1
    mask = None
    pieces = []
    end = repeated = generated = stored = tables = 0
    while k:
        start = flags.find(1, end)
        if mixed:
            stop = flags.find(0, start+1, start+k)
            if stop < 0:  # all remaining ones form the final interval
                end = start+k
                pieces.append((start, end))
                break
            if stop-start >= 256:
                pieces.append((start, stop))
                k -= stop-start
                end = stop+1
                continue
            repeated += stop-start  # successful search through the first zero
        if mask is None:
            mask = memoryview(flags)
        end = min(n, start+256)
        base = min(start, n-256)  # slide the final table left instead of padding
        offsets = bytes(compress(range(start-base, end-base), mask[start:end]))
        pieces.append((base, offsets))
        k -= len(offsets)
        stored += len(offsets)
        tables += 1
        generated += end-start
    # Each table's first one was seen by both find and compress.
    return pieces, end+tables+repeated, generated, stored, tables


def _gather(data, pieces, stream):
    if len(data) == 256:
        order = pieces[0][1]
        return bytes(map(data.__getitem__, order)) if stream else order.translate(data)
    if len(pieces) == 1 and type(pieces[0][1]) is int:
        start, stop = pieces[0]
        return data[start:stop]
    view = memoryview(data)
    if stream:
        return bytes(chain.from_iterable(
            map(view[b:b+256].__getitem__, offsets) for b, offsets in pieces))
    if len(pieces) == 1:
        b, offsets = pieces[0]
        return offsets.translate(view[b:b+256])
    return b"".join(view[b:o] if type(o) is int else o.translate(view[b:b+256])
                    for b, o in pieces)


def _absolute(flags):
    # Use the narrowest available native absolute index, including byte offsets.
    n = len(flags)
    positions = compress(range(n), flags)
    if n <= 256:
        return bytes(positions), 1
    from array import array
    for code in "HIQ":
        result = array(code)
        if n <= (1 << (8 * result.itemsize)):
            result.extend(positions)
            return result, result.itemsize
    raise OverflowError("input too large")


def _charge(log, kind, mask, generated, stored, loaded, source, temp, output,
            pairs=0, views=0, scalar=0, bulk=0):
    if log is not None:
        log.update(path=kind, mask=mask, generated=generated, stored=stored,
                   loaded=loaded, source=source, temp=temp, output=output,
                   pairs=pairs, views=views, scalar=scalar, bulk=bulk,
                   traffic=mask + stored + loaded + source + 2*temp + output)


def _apply(flags, columns, how, log=None):
    if type(flags) is not bytes or not columns or any(type(x) is not bytes for x in columns):
        raise TypeError("expected bytes flags and at least one bytes column")
    n, c = len(flags), len(columns)
    if any(len(x) != n for x in columns):
        raise ValueError("expected one byte per field")
    k = flags.count(1)
    if k != n and k + flags.count(0) != n:
        raise ValueError("flags must be 0 or 1")
    if k == n or not k:
        _charge(log, "reuse", 0, 0, 0, 0, 0, 0, 0)
        return columns if k else (b"",) * c
    if k == 1:
        i = flags.find(1)
        _charge(log, "single", i+1, 0, 0, 0, c, 0, c)
        return tuple(x[i:i+1] for x in columns)

    m, t = k*c, (n+255)//256
    if how == "pick":
        # Upper bounds from lengths and validated count only. One byte per
        # logical transfer, including staging both sides of a possible join.
        upper = n+k+3*m if t == 1 else n+t+2*k+5*m
        if n < 256 or c == 1:
            how = "direct"
        elif k < 4*t:
            how = "indexed"
        else:
            how = "mixed" if upper < 2*c*n+m else "direct"
    if how == "direct" or (n < 256 and how in ("tables", "stream", "mixed")):
        _charge(log, "direct", c*n, 0, 0, 0, c*n, 0, m)
        return tuple(bytes(compress(x, flags)) for x in columns)
    if how == "indexed":
        positions, size = _absolute(flags)
        _charge(log, how, n, n, size*k, size*m, m, 0, m, scalar=m)
        return tuple(bytes(map(x.__getitem__, positions)) for x in columns)
    if how not in ("tables", "stream", "mixed"):
        raise ValueError("unknown strategy")
    pieces, scan, generated, stored, a = _plan(flags, k, how == "mixed")
    p = len(pieces)
    stream = how == "stream"
    views = 0 if n == 256 else (a+1 if a else 0) + (c*(p+1) if a or p > 1 else 0)
    _charge(log, how, scan, generated, stored, stored*c, m,
            stored*c if p > 1 and not stream else 0, m,
            pairs=p, views=views, scalar=m if stream else 0, bulk=0 if stream else a*c)
    return tuple(_gather(x, pieces, stream) for x in columns)


def pick(flags, *columns):
    """Return packed columns in stable row order. All inputs must be plain bytes."""
    return _apply(flags, columns, "pick")


def _prior(module, flags, columns, log):
    # Optional cross-check against the unchanged general fixed-width method.
    work = {}
    result = module._run(flags, columns, "auto", work)
    assert result == module.select(flags, *columns)
    _charge(log, work["mode"].split("/")[0],
            work["search"] + work["gate"] + work["filter"], 0, 0, 0,
            work["read"] - work["temporary"], work["temporary"], work["written"],
            pairs=work["planned"], views=work["views"])
    return result


def examples(seed):
    from random import Random
    rng = Random(seed)

    def batch(label, n, c, positions):
        flags = bytearray(n)
        for pos in positions:
            flags[pos] = 1
        return label, bytes(flags), tuple(rng.randbytes(n) for _ in range(c))

    # Per-cell attributes of visible squares on a 16 by 16 game board.
    yield batch("board", 256, 8, rng.sample(range(256), 38))
    # Twelve route status codes per day. Four calendar exceptions move service.
    days = list(range(3, 365, 7))
    for i in rng.sample(range(52), 4):
        days[i] += rng.choice((-1, 1))
    yield batch("calendar", 365, 12, days)
    # Six byte-sized annotation planes for selected tokens of a generated file.
    yield batch("tokens", 70001, 6, rng.sample(range(70001), 2432))
    # A short region crossing the usual fixed tile boundary.
    yield batch("crossing", 513, 5, [188, 334] + rng.sample(range(189, 334), 35))
    yield batch("bursts", 8192, 4, (s+i for s in (200, 3100, 7011) for i in range(512)))
    yield batch("rare", 8192, 5, range(rng.randrange(256), 8192, 256))
    yield batch("dense", 4096, 8, rng.sample(range(4096), 3400))
    yield batch("bands", 4096, 8, (s+i for s in range(16, 4096, 1024) for i in range(850)))
    yield batch("alternate", 8192, 3, range(0, 8192, 2))


def verify(flags, columns, prior=None):
    positions = [i for i, bit in enumerate(flags) if bit]
    expected = tuple(bytes(col[i] for i in positions) for col in columns)
    logs = {}
    for how in ("direct", "indexed", "stream", "tables", "pick"):
        work = logs[how] = {}
        result = _apply(flags, columns, how, work)
        assert type(result) is tuple and all(type(x) is bytes for x in result)
        assert result == expected, how
    assert pick(flags, *columns) == expected
    if prior is not None:
        logs["prior"] = {}
        assert _prior(prior, flags, columns, logs["prior"]) == expected
    n, c, k = len(flags), len(columns), len(positions)
    if logs["pick"]["path"] in ("mixed", "indexed"):
        assert logs["pick"]["traffic"] < logs["direct"]["traffic"]
        assert logs["pick"]["bulk"] * 4 <= k*c
    if n >= 256 and 1 < k < n:
        for mixed in (False, True):
            pieces, scan, gen, stored, a = _plan(flags, k, mixed)
            actual = []
            for base, item in pieces:
                if type(item) is int:
                    actual.extend(range(base, item))
                else:
                    assert 0 <= base <= n-256 and item
                    actual.extend(base+i for i in item)
            assert actual == positions
            assert len(pieces) <= (n+255)//256 and scan <= n+a+stored and gen <= n
        assert _apply(flags, columns, "mixed") == expected
    return logs


def checks(prior=None):
    from random import Random
    rng = Random(41471)
    sites = (0, 1, 254, 255, 256, 257, 510, 511, 512, 513)
    cols = (rng.randbytes(514), bytes(range(256))*2 + b"\x00\xff")
    for bits in range(1 << len(sites)):
        flags = bytearray(514)
        selected = [site for i, site in enumerate(sites) if bits & (1 << i)]
        for site in selected:
            flags[site] = 1
        verify(bytes(flags), cols, prior)
        if selected:
            parts = _plan(bytes(flags), len(selected))[0]
            # Minimum number of width-256 intervals by independent DP.
            costs = [0]
            for j, end in enumerate(selected):
                costs.append(1 + min(costs[i] for i in range(j+1) if end-selected[i] < 256))
            assert len(parts) == costs[-1]

    # Join a 255/256/257-byte span, two scattered rows, and a short final run.
    blocks = (rng.randbytes(1025), rng.randbytes(1025))
    for length in (255, 256, 257):
        mask = bytearray(1025)
        mask[11:11+length] = bytes([1]) * length
        mask[500] = mask[650] = mask[-2] = mask[-1] = 1
        log = verify(bytes(mask), blocks, prior)["pick"]
        a, stored, scan = (2, 257, 1283) if length == 255 else (1, 2, 1027)
        assert log["pairs"] == 3 and log["views"] == a+9
        assert log["bulk"] == 2*a and log["mask"] == scan
        assert log["stored"] == stored and log["temp"] == 2*stored

    saved = []
    reused = []
    for n in (0, 1, 2, 33, 255, 256, 257, 511, 512, 513, 4096, 65535, 65536, 65537):
        for k in sorted({0, min(1, n), n//5, n//2, n}):
            mask = bytearray(n)
            for pos in rng.sample(range(n), k):
                mask[pos] = 1
            first = rng.randbytes(n)
            reused[:] = [first] if k == n//2 else [first, rng.randbytes(n), first]
            flags = bytes(mask)
            verify(flags, tuple(reused), prior)
            oracle = tuple(bytes(x for x, b in zip(col, flags) if b) for col in reused)
            saved.append((pick(flags, *reused), oracle))
            reused.clear()
    for answer, oracle in saved:
        assert answer == oracle
    for exc, args in ((TypeError, (b"",)), (TypeError, (b"", bytearray())),
                      (TypeError, (bytearray(), b"")), (ValueError, (b"\x02", b"a")),
                      (ValueError, (b"\x01", b"")), (ValueError, (b"", b"x"))):
        try:
            pick(*args)
        except exc:
            continue
        raise AssertionError("accepted invalid input")
    print("OK 1024 boundary masks, minimum cover, mixed runs, saved replies", len(saved), "and errors")


def main():
    import sys
    if not __debug__:
        raise RuntimeError("enable assertions")
    prior = None
    if sys.argv[1:] == ["--prior"]:
        import experiment as prior
    elif sys.argv[1:]:
        raise SystemExit("use --prior only if the companion experiment is on the import path")
    checks(prior)
    print("seed case N K C checked policy path mask generated stored loaded source temp output"
          " pairs views scalar bulk traffic")
    for seed in (58103, 90217, 314159):
        for label, flags, columns in examples(seed):
            logs = verify(flags, columns, prior)
            if seed != 58103 and label != "tokens":
                continue
            for policy, work in logs.items():
                print(seed, label, len(flags), sum(flags), len(columns), 2*len(flags),
                      policy, *work.values())


if __name__ == "__main__":
    main()
