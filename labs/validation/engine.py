"""Validate local JSON rows, with bounded byte reuse and optional prefix checks."""
from __future__ import annotations

from collections import OrderedDict
from threading import Lock

if __package__:
    from .layout import learn
    from .prefix import PrefixGuard
    from .schema import Node, PARSE_ERRORS, decoder, natural, normalize
else:
    from layout import learn
    from prefix import PrefixGuard
    from schema import Node, PARSE_ERRORS, decoder, natural, normalize


class Validator:
    """One schema snapshot, one bounded verdict cache and one learned layout.

    Input consists of immutable UTF-8 bytes. The public result is a boolean.
    A Validator can be shared across threads. Use one Stream per document.
    """

    def __init__(self, schema: dict, *, cache_bytes=1 << 20, max_bytes=1 << 20,
                 max_entries=1024, use_layout=True, layout_bytes=1 << 19):
        self._schema = normalize(schema)
        self._root = Node(self._schema)
        self._decoder = decoder()
        self._max_bytes = natural(max_bytes, 'max_bytes')
        self._entries = natural(max_entries, 'max_entries')
        self._cache_bytes = natural(cache_bytes, 'cache_bytes')
        cap = natural(layout_bytes, 'layout_bytes')
        if type(use_layout) is not bool:
            raise ValueError('use_layout must be boolean')
        self._layout_bytes = min(cap, self._cache_bytes) if use_layout and self._entries else 0
        self._lock = Lock()
        self.clear()

    @property
    def max_bytes(self):
        return self._max_bytes

    def clear(self):
        """Release retained data and reset counters."""
        with self._lock:
            self._cache = OrderedDict()
            self._hot = None
            self._hot_hits = 0
            self._size = self._hits = self._evictions = self._full = 0
            self._layout = self._sample = None
            self._layouts = self._matches = self._fields = self._retries = self._compact = self._window = 0
            self._misses = self._delay = 0

    def info(self):
        """Return counters and payload sizes, exclusive of interpreter overhead."""
        with self._lock:
            return dict(entries=len(self._cache), payload_bytes=self._size, hits=self._hits,
                        hot_hits=self._hot_hits, evictions=self._evictions, full=self._full, layouts=self._layouts,
                        layout_hits=self._matches, fields_rechecked=self._fields,
                        layout_misses=self._retries, compact_hits=self._compact, window_hits=self._window,
                        layout_bytes=self._layout.size if self._layout else 0)

    def _observe(self, data, text, value):
        if self._delay:
            self._delay -= 1
            return
        if not 768 <= len(data) <= self._layout_bytes:
            return
        sample = self._sample
        # Try four dispersed 64-byte spans near their old positions. This
        # guides training only. Any overlap or collision is harmless.
        locations = [len(data)*n//5 for n in range(1, 5)]
        self._sample = len(data), [(i, data[i:i+64]) for i in locations]
        if not sample or not len(data)//2 <= sample[0] <= 2*len(data):
            return
        radius = 4096 if self._root.item is not None else 64
        if not any(data.find(part, max(0,i-radius), i+radius+64) >= 0 for i,part in sample[1]):
            return
        self._sample = None
        self._layout = learn(text, self._root, value, len(data), self._layout_bytes)
        if self._layout is None:
            self._delay = 32
        else:
            self._layouts += 1

    def _miss(self, data):
        try:
            text = data.decode('utf-8', 'strict')
        except UnicodeDecodeError:
            self._full += 1
            return False
        if self._layout is not None:
            previous = self._layout.fast_hits
            earlier = self._layout.window_hits
            try:
                changed = self._layout.match(text, self._decoder, len(data))
            except RecursionError:
                # An interrupted probe cannot supply a verdict or a reference.
                self._layout = None
                changed = -1
            if changed >= 0:
                self._compact += self._layout.fast_hits - previous
                self._window += self._layout.window_hits - earlier
                self._matches += 1
                self._fields += changed
                self._misses = 0
                return True
            self._retries += 1
            self._misses += 1
            if self._misses >= 2:
                self._layout = None
                self._misses = 0
                self._delay = 32
        self._full += 1
        try:
            value = self._decoder.decode(text)
            valid = self._root.check(value, 0)
        except RecursionError:
            # Interpreter stack headroom depends on the caller. A resource
            # failure is not evidence against the bytes. Retry from the start
            # and let any second resource failure escape before cache insertion.
            return PrefixGuard._check_complete(self._schema, text)
        except PARSE_ERRORS:
            return False
        if valid and self._layout is None and self._layout_bytes:
            try:
                self._observe(data, text, value)
            except RecursionError:
                # Learning is optional. Full validation has already succeeded.
                self._sample = self._layout = None
        return valid

    def validate(self, data: bytes) -> bool:
        if type(data) is not bytes:
            raise TypeError('expected immutable bytes')
        size = len(data)
        if size > self._max_bytes:
            return False
        with self._lock:
            cache = self._cache
            keep = self._entries and self._cache_bytes and size <= self._cache_bytes
            if keep:
                # When the most recently used row repeats, bytes equality
                # avoids even hashing the new buffer. Keep the canonical
                # key reference, never a duplicate buffer from the caller.
                last = self._hot
                if last is not None and last[0] == data:
                    self._hits += 1
                    self._hot_hits += 1
                    return last[1]
                found = cache.get(data)
                if found is not None:
                    self._hits += 1
                    self._hot = found
                    cache.move_to_end(found[0])
                    return found[1]
            result = self._miss(data)
            if keep:
                while len(cache) >= self._entries or self._size + size > self._cache_bytes:
                    key, _ = cache.popitem(last=False)
                    self._size -= len(key)
                    self._evictions += 1
                cache[data] = self._hot = (data, result)
                self._size += size
            return result

    def stream(self, early=True, *, horizon=None):
        """Begin one input. Feed may only reject. Call finish for acceptance."""
        if type(early) is not bool:
            raise ValueError('early must be boolean')
        if horizon is not None:
            natural(horizon, 'horizon')
        return Stream(self, early, horizon)


class Stream:
    __slots__ = ('_owner', '_buffer', '_guard', '_failed', '_answer')

    def __init__(self, owner, early, horizon=None):
        self._owner = owner
        self._buffer = bytearray()
        self._guard = PrefixGuard(owner._schema, horizon=horizon) if early and horizon != 0 else None
        self._failed = False
        self._answer = None

    def feed(self, chunk: bytes) -> bool:
        if self._answer is not None:
            raise RuntimeError('stream already finished')
        if type(chunk) is not bytes:
            raise TypeError('expected immutable bytes')
        if self._failed:
            return False
        if (len(chunk) > self._owner._max_bytes - len(self._buffer)
                or (self._guard is not None and not self._guard.feed(chunk))):
            self._failed = True
            self._buffer.clear()
            self._guard = None
            return False
        if self._guard is not None and self._guard.exhausted:
            self._guard = None
        self._buffer.extend(chunk)
        return True

    def finish(self) -> bool:
        if self._answer is None:
            self._guard = None
            self._answer = not self._failed and self._owner.validate(bytes(self._buffer))
            self._buffer.clear()
        return self._answer
