"""Check complete reports against the reference and verify the simulated counters."""

import json

if __package__:
    from .stream import cases
else:
    from stream import cases


def _reference(names, values):
    rows = sorted(zip(names, values))
    return (json.dumps(rows, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
            + "\n").encode("ascii")


def _compare(names, frames, factory):
    forward = factory(names)
    reversed_labels = factory(names[::-1])
    retained = []
    total = 0
    for values in frames:
        expected = _reference(names, values)
        result = forward.encode(values)
        assert type(result) is bytes and result == expected
        other = reversed_labels.encode(values[::-1])
        assert type(other) is bytes and other == expected
        retained.append((result, expected))
        total += len(result)
    assert all(got == expected for got, expected in retained)
    return total


def _status(frames):
    total = frames[0][4] + frames[0][7]
    done = errors = size = elapsed = 0
    for accepted, batch, size_now, clock, processed, bp, rejected, remaining in frames:
        assert 0 < batch <= 1400 and (batch >= 1000 or remaining == 0)
        assert accepted + rejected == processed == done + batch
        assert 0 <= rejected - errors <= min(6, batch)
        assert size_now > size and clock > elapsed
        assert processed + remaining == total and remaining >= 0
        assert bp * total <= 10_000 * processed < (bp + 1) * total
        done, errors, size, elapsed = processed, rejected, size_now, clock
    assert done == total


def _queue(frames):
    last = None
    for values in frames:
        readers = set()
        pending = 0
        for i in range(0, len(values), 7):
            accepted, gauge, rejected, path, state, total, owner = values[i:i + 7]
            done = accepted + rejected
            assert 0 <= done <= total and min(accepted, rejected) >= 0
            percent = done * 100 // total
            assert gauge == ("█" * (10 * done // total)).ljust(10, "░") + f" {percent}%"
            if owner is None:
                assert (state, done) in (("queued", 0), ("done", total))
            else:
                assert state == "reading" and done < total and owner not in readers
                readers.add(owner)
            pending += done < total
            if last is None:
                assert done == 0
            else:
                good, _, bad, name, _, limit, worker = last[i:i + 7]
                assert name == path and limit == total and accepted >= good and rejected >= bad
                if worker is None:
                    assert done == good + bad
                else:
                    assert 0 < done - good - bad <= 1500
                    assert owner == worker or done == total
        assert len(readers) == min(4, pending)
        last = values
    assert pending == 0


def _check(sample, width):
    names, frames, factory = sample
    assert type(names) is tuple and len(set(names)) == len(names)
    assert 4 <= len(names) <= 800 and all(type(k) is str and len(k) <= 2048 for k in names)
    assert type(frames) is list and 40 <= len(frames) <= 200
    assert 1000 <= len(names) * len(frames) <= 30000
    for values in frames:
        assert type(values) is tuple and len(values) == len(names)
        assert all(x is None or (type(x) is str and len(x) <= 2048)
                   or (type(x) is int and abs(x) <= 10**18) for x in values)
    size = _compare(names, frames, factory)
    assert size < 4 * 1024**2
    changed = sum(old[i:i + width] != new[i:i + width]
                  for old, new in zip(frames, frames[1:]) for i in range(0, len(names), width))
    possible = len(names) // width * (len(frames) - 1)
    print(f"{len(names)} labels, {len(frames)} frames, {size} bytes, "
          f"{changed}/{possible} groups of {width} changed")


def _boundaries(status, shards):
    # Two different Python strings can even have the same ASCII JSON spelling.
    labels = tuple(sorted(("", "\0", "\n", '"', "%(key)s", "%%", "%d", "\\", "A", "é",
                           "x" * 2048, "\ud800", "\ud83d\udca1", "💡")))
    limit = 10**18
    signed = (-limit, -1, 0, 9, 10, 99, 100, limit)
    _compare(labels[:8], [signed, signed, signed[::-1], signed], status)
    row = (-limit, '10% "quoted"\t\\', 0, "e\u0301\ud800", "💡", limit, None)
    other = (0, "", 7, "%%\n%(x)r", "x" * 2048, 10, "null")
    _compare(labels[:7], [row, row, other, row], shards)
    original = row + other
    frames = [original]
    for i, value in enumerate(other + row):
        frames.extend((original[:i] + (value,) + original[i + 1:], original))
    _compare(labels, frames, shards)


def main():
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and set(data) == {"batch-status", "shard-queue"}
        assert data == cases(seed)
        status, queue = data["batch-status"], data["shard-queue"]
        _status(status[1])
        _queue(queue[1])
        print(f"seed {seed} batch-status", end="  ")
        _check(status, 1)
        print(f"seed {seed} shard-queue", end="  ")
        _check(queue, 7)
    _boundaries(status[2], queue[2])
    print("escaping, integer bounds, nulls, field edits and reversions passed")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable checks")
    main()
