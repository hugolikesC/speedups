"""Incremental, byte-exact JSON snapshots from complete edit notifications."""

from bisect import bisect_left
from itertools import islice
import json


_TARGET = 32
_LIMIT = 2 * _TARGET
_BYTE_LIMIT = 16 * 1024

# The contract rules out cycles. The standard accelerator needs no marker
# table in that case. Keep the portable public encoder as a fallback.
_encoder = json.JSONEncoder(ensure_ascii=True, separators=(",", ":"),
                            allow_nan=False, check_circular=False)
_quote = json.encoder.encode_basestring_ascii
try:
    _write = json.encoder.c_make_encoder(
        None, _encoder.default, _quote, None, ":", ",", False, False, False
    )
except (AttributeError, TypeError):
    def _write(value, level):
        return (_encoder.encode(value),)


def _separate(inner, count):
    # The caller strips the first row's opening [" and the last row's ].
    # Every real gap contributes a non-overlapping delimiter. It can occur
    # elsewhere too. One extra match is enough to reject the shortcut.
    fragments = inner.split('],["', count)
    if len(fragments) == count:
        return [f'["{fragment}]' for fragment in fragments]
    return None


def _open(body, count):
    """Recover complete row texts from a packed run, preserving exact spelling."""
    text = body.decode("ascii")
    if count == 1:
        return [text]
    rows = _separate(text[2:-1], count)
    if rows is not None:
        return rows

    # Only the decoder's end offsets are significant. Re-encoding its values
    # could conflate two distinct raw names with the same ASCII escape.
    read = json.JSONDecoder().raw_decode
    rows = []
    start = 0
    for _ in range(count):
        _, end = read(text, start)
        rows.append(text[start:end])
        start = end + 1
    return rows


def _pack(keys, rows):
    """Repartition a changed run by both cardinality and encoded size."""
    # Spread a small tail across the runs. A single oversized row stands alone.
    groups = (len(rows) + _TARGET - 1) // _TARGET
    width = (len(rows) + groups - 1) // groups
    start = size = 0
    for i, row in enumerate(rows):
        if size and (i - start >= width or size + len(row) > _BYTE_LIMIT):
            part = rows[start:i]
            yield keys[start:i], part, ",".join(part).encode("ascii")
            start, size = i, 0
        size += len(row) + 1  # Include the separator for a possible next row.
    if size:
        part = rows[start:]
        yield keys[start:], part, ",".join(part).encode("ascii")


def _batch(keys, changes):
    pairs = [(key, changes[key]) for key in keys]
    return "".join(_write(pairs, 0))[1:-1].encode("ascii")


def _many(changes):
    """Encode short runs in insertion order, stopping on delimiter ambiguity."""
    pending = iter(changes.items())
    encoded = []
    while pairs := list(islice(pending, 128)):
        text = "".join(_write(pairs, 0))
        rows = _separate(text[3:-2], len(pairs))
        if rows is None:
            # A delimiter collision makes individual encoding preferable.
            encoded.extend("".join(_write(pair, 0)) for pair in pairs)
            encoded.extend("".join(_write(pair, 0)) for pair in pending)
            break
        encoded.extend(rows)
    return zip(changes, encoded)


class _Encoder:
    __slots__ = ("blocks", "ends", "parts", "answer", "size", "index")

    def __init__(self):
        self.blocks = []
        self.ends = []
        self.parts = []
        self.answer = b"[]\n"
        self.size = 0
        self.index = None

    def _install(self, runs):
        # Each run owns its sorted names. Rows stay packed until first edit.
        self.index = None
        self.blocks = [(keys, rows) for keys, rows, body in runs]
        self.ends = [keys[-1] for keys, rows, body in runs]
        if not runs:
            self.parts = []
            self.answer = b"[]\n"
            return self.answer
        parts = [b","] * (2 * len(runs) + 1)
        parts[0], parts[-1] = b"[", b"]\n"
        parts[1::2] = [body for keys, rows, body in runs]
        self.parts = parts
        self.answer = b"".join(parts)
        return self.answer

    def _load(self, changes):
        order = sorted(changes)
        self.size = len(order)
        runs = []
        for start in range(0, self.size, _TARGET):
            keys = order[start:start + _TARGET]
            runs.append((keys, None, _batch(keys, changes)))
        return self._install(runs)

    def _replace(self, changes):
        # Equal cardinality and a successful lookup of every old key prove
        # equal membership. Do not change state until all lookups succeed.
        bodies = [_batch(keys, changes) for keys, rows in self.blocks]
        if bodies == self.parts[1::2]:
            return self.answer
        self.blocks = [(keys, None) for keys, rows in self.blocks]
        self.parts[1::2] = bodies
        self.answer = b"".join(self.parts)
        return self.answer

    def _rebalance(self):
        runs = []
        for i, (keys, rows) in enumerate(self.blocks):
            if not keys:
                continue
            body = self.parts[2 * i + 1]
            if body is None:
                runs.extend(_pack(keys, rows))
            elif (runs and len(keys) + len(runs[-1][0]) <= _TARGET
                  and len(body) + len(runs[-1][2]) < _BYTE_LIMIT):
                left, saved, data = runs.pop()
                both = saved + rows if saved is not None and rows is not None else None
                runs.append((left + keys, both, b",".join((data, body))))
            else:
                runs.append((keys, rows, body))
        return self._install(runs)

    def apply(self, changes, removed):
        count = len(changes)
        if not count and not removed:
            return self.answer
        blocks = self.blocks
        if count + len(removed) >= self.size:
            if not self.size:
                return self._load(changes) if count else self.answer
            if count == self.size and not removed:
                try:
                    return self._replace(changes)
                except KeyError:
                    pass  # An old name was missing. No state changed.
            else:
                gone = set(removed)
                if all(key in changes or key in gone
                       for keys, rows in blocks for key in keys):
                    return self._load(changes)

        # Route the entire frame against the OLD boundaries. Clamp the final
        # interval so it also receives new keys beyond the previous maximum.
        ends = self.ends
        last = len(ends) - 1
        parts = self.parts
        # One write without removals can touch just one block. Allocate a
        # deduplication set only for a potentially multi-edit frame.
        dirty = None if count == 1 and not removed else set()
        for key in removed:
            if key in changes:  # Replacement overrides the deletion.
                continue
            i = bisect_left(ends, key, 0, last) if last else 0
            keys, rows = blocks[i]
            j = bisect_left(keys, key)
            if j < len(keys) and keys[j] == key:
                self.index = None
                if rows is None:
                    rows = _open(parts[2 * i + 1], len(keys))
                    blocks[i] = (keys, rows)
                keys.pop(j)
                rows.pop(j)
                self.size -= 1
                dirty.add(i)

        # Many replacements can pay for a direct name-to-slot map. A
        # layout change invalidates it before any further use.
        positions = self.index
        if (positions is None and not removed and _TARGET <= count < self.size
                and count * 8 >= self.size):
            positions = self.index = {
                name: (i, j) for i, (names, _) in enumerate(blocks)
                for j, name in enumerate(names)
            }
        overflow = None
        # Tiny rows often have a cheaper scalar path. Large serialized
        # rows are expensive to split. Use the last result as a cost hint.
        batched = (count >= _TARGET
                   and 32 * self.size <= len(self.answer) < 512 * self.size)
        edits = _many(changes) if batched else changes.items()
        for item in edits:
            key = item[0]
            slot = positions.get(key) if positions else None
            if slot is None:
                i = bisect_left(ends, key, 0, last) if last else 0
                keys, rows = blocks[i]
                j = bisect_left(keys, key)
            else:
                i, j = slot
                keys, rows = blocks[i]
            if rows is None:
                rows = _open(parts[2 * i + 1], len(keys))
                blocks[i] = (keys, rows)
            # bool is an int subclass but has a different JSON spelling.
            value = item[1]
            if batched:
                row = value
            elif type(value) is int:
                row = f'[{_quote(key)},{value}]'
            else:
                row = "".join(_write(item, 0))
            if slot is not None or (j < len(keys) and keys[j] == key):
                if rows[j] == row:
                    continue
                rows[j] = row
            else:
                positions = self.index = None
                if len(keys) < _LIMIT:
                    keys.insert(j, key)
                    rows.insert(j, row)
                else:
                    # A reverse-sorted burst must not cause quadratic shifts.
                    # Distinct change names permit deferral until the end.
                    if overflow is None:
                        overflow = {}
                    overflow.setdefault(i, {})[key] = row
                self.size += 1
            if len(row) > _BYTE_LIMIT and len(keys) > 1:
                # Avoid building a large temporary body just to split it.
                parts[2 * i + 1] = None
            if dirty is None:
                dirty = (i,)
            else:
                dirty.add(i)

        if not dirty:
            return self.answer
        if overflow:
            for i, extra in overflow.items():
                keys, rows = blocks[i]
                extra.update(zip(keys, rows))
                keys = sorted(extra)
                blocks[i] = (keys, [extra[key] for key in keys])

        reshape = False
        for i in dirty:
            keys, rows = blocks[i]
            p = 2 * i + 1
            if (not keys or len(keys) > _LIMIT or parts[p] is None
                    or (len(keys) > 1 and len(parts[p]) > _BYTE_LIMIT)):
                parts[p] = None
                reshape = True
                continue
            body = ",".join(rows).encode("ascii")
            if len(body) > _BYTE_LIMIT and len(keys) > 1:
                parts[p] = None
                reshape = True
                continue
            ends[i] = keys[-1]
            parts[p] = body
        if reshape:
            return self._rebalance()
        self.answer = b"".join(parts)
        return self.answer


def make():
    """Return an independent encoder starting with an empty snapshot."""
    return _Encoder()
