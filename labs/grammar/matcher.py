"""Exact overlapping dictionary search for bytes, with composable chunk counts.

Match triples are (start, end_exclusive, pattern_id), ordered by end, start,
then ID. State 0 starts a new stream. No text or chunk cache is retained.
"""

from collections import deque
from collections.abc import Iterator
from heapq import heapify, heappop, heappush

if __package__:
    from ._byte_inputs import exact_bytes
else:
    from _byte_inputs import exact_bytes


class Matcher:
    """Reusable byte Aho-Corasick machine. Empty patterns are not allowed."""

    # A full row costs about 2 KiB on 64-bit Python. Leaf states share rows.
    _MAX_ROWS = 8192
    _SMALL = 24
    _BLOCK = 65536
    _PRESENT = bytes([0] + [1]*255)

    def __init__(self, patterns: list[bytes]):
        if isinstance(patterns, (bytes, bytearray, str)):
            raise TypeError("expected a collection of byte patterns")
        patterns = tuple(patterns)
        normalized = None
        edges = [{}]
        ends = [[]]
        widths = [0]
        unique = {}
        for i, word in enumerate(patterns):
            if type(word) is not bytes:
                word = exact_bytes(word, "each pattern must be bytes")
                if normalized is None:
                    normalized = list(patterns)
                normalized[i] = word
            if not word:
                raise ValueError("empty patterns are not supported")
            at = unique.get(word)
            if at is None:
                at = 0
                for byte in word:
                    nxt = edges[at].get(byte)
                    if nxt is None:
                        nxt = len(edges)
                        edges[at][byte] = nxt
                        edges.append({})
                        ends.append([])
                        widths.append(0)
                    at = nxt
                widths[at] = len(word)
                unique[word] = at
            ends[at].append(i)

        self.patterns = patterns if normalized is None else tuple(normalized)
        n = len(edges)
        fail = [0] * n
        link = [0] * n
        weight = [0] * n
        dense = sum(map(bool, edges)) <= self._MAX_ROWS
        rows = [None] * n if dense else None
        if dense:
            root = [0] * 256
            for c, t in edges[0].items():
                root[c] = t
            rows[0] = root
        queue = deque(edges[0].values())
        while queue:
            s = queue.popleft()
            f = fail[s]
            link[s] = f if ends[f] else link[f]
            weight[s] = len(ends[s]) + weight[f]
            if dense:
                base = rows[f]
                rows[s] = base.copy() if edges[s] else base
            for c, t in edges[s].items():
                if dense:
                    rows[s][c] = t
                    fail[t] = base[c]
                else:
                    v = f
                    while v and c not in edges[v]:
                        v = fail[v]
                    fail[t] = edges[v].get(c, 0)
                queue.append(t)

        self.state_count = n
        self._rows = rows
        self._edges = None if dense else edges
        self._fail = None if dense else fail
        self._link = link
        self._weight = weight
        self._ends = ends
        self._widths = widths
        self._unique = unique
        self._longest = max(widths)
        # A common prefix on equal-length patterns supports a C-level skip
        # from one possible match start to the next. Always verify all bytes.
        self._anchor = b''
        self._lanes = ()
        if unique and all(len(w) == self._longest for w in unique):
            if len(unique) == 1:
                self._anchor = next(iter(unique))
            else:
                node = depth = 0
                while len(edges[node]) == 1:
                    node = next(iter(edges[node].values()))
                    depth += 1
                self._anchor = next(iter(unique))[:depth]
                if not depth and len(unique) >= 16 and 2 <= self._longest <= 256:
                    self._lanes = self._make_lanes(unique, self._longest)
        # A border is a proper prefix that is also a suffix. A suffix may
        # be in the trie solely because a different pattern begins there.
        def unbordered(word, terminal):
            node = fail[terminal]
            if not node:
                return True
            suffixes = set()
            while node:
                suffixes.add(node)
                node = fail[node]
            for byte in word:
                node = edges[node][byte]
                if node in suffixes:
                    return False
            return True

        self._small = ()
        if 0 < len(unique) <= self._SMALL:
            self._small = tuple(
                (w, len(ends[s]), unbordered(w, s))
                for w, s in unique.items()
            )

        self._native = bool(self._small or self._anchor or self._lanes)

    @staticmethod
    def _make_lanes(unique, width):
        """An eight-way byte filter. Full dictionary lookup decides membership."""
        fields = []
        mass = [1]*8
        scale = 1
        sample = min(8, width)
        for i in range(sample):
            pos = i*(width-1)//(sample-1)
            table = bytearray(256)
            counts = [0]*8
            for j, word in enumerate(unique):
                lane, c = j & 7, word[pos]
                bit = 1 << lane
                if not (table[c] & bit):
                    counts[lane] += 1
                    table[c] |= bit
            fields.append((pos, bytes(table)))
            # A union bound on candidate frequency for uniform independent
            # bytes helps choose work only. It never decides a match.
            mass = [v*w for v, w in zip(mass, counts)]
            scale *= 256
            if len(fields) >= 2 and 128*sum(mass) <= scale:
                break
        return tuple(fields) if 24*sum(mass) <= scale else ()

    def _candidate_blocks(self, data, first=0):
        """Mask starts by eight buckets, or request fallback from a dense block."""
        stop = len(data) - self._longest + 1
        (pos, table), *rest = self._lanes
        for base in range(first, stop, self._BLOCK):
            n = min(stop - base, self._BLOCK)
            a = base + pos
            bits = int.from_bytes(data[a:a+n].translate(table), 'little')
            for j, mask in rest:
                if not bits:
                    break
                a = base + j
                bits &= int.from_bytes(data[a:a+n].translate(mask), 'little')
            if not bits:
                continue
            flags = bits.to_bytes(n, 'little')
            if n - flags.count(0) > 8 + n//24:
                yield base, None
                return
            yield base, flags.translate(self._PRESENT)

    def _check(self, state, data):
        if type(state) is not int:
            raise TypeError("state must be an integer")
        if not 0 <= state < self.state_count:
            raise ValueError("invalid matcher state")
        return data if type(data) is bytes else exact_bytes(data, "data must be bytes")

    def _scan(self, state, data):
        """Automaton scan, including counts on terminal failure links."""
        total = 0
        weights, rows = self._weight, self._rows
        if rows is not None:
            for c in data:
                state = rows[state][c]
                total += weights[state]
        else:
            edges, fail = self._edges, self._fail
            for c in data:
                while state and c not in edges[state]:
                    state = fail[state]
                state = edges[state].get(c, 0)
                total += weights[state]
        return state, total

    def _native_count(self, data, consumed):
        """Count matches ending after consumed, or decline a dense workload."""
        cap = 8 + len(data) // 24
        if self._anchor and len(self._unique) > 1:
            width, anchor = self._longest, self._anchor
            if width <= 256:
                hits = 0
                i = max(0, consumed - width + 1)
                get, ends = self._unique.get, self._ends
                while (i := data.find(anchor, i)) >= 0:
                    hits += len(ends[get(data[i:i+width], 0)])
                    i += 1
                    cap -= 1
                    if cap < 0:
                        return None
                return hits
        if self._lanes and len(data) >= 512:
            width, total = self._longest, 0
            get, ends = self._unique.get, self._ends
            first = max(0, consumed - width + 1)
            for base, flags in self._candidate_blocks(data, first):
                if flags is None:
                    return None
                i = 0
                while (i := flags.find(1, i)) >= 0:
                    pos = base + i
                    total += len(ends[get(data[pos:pos+width], 0)])
                    i += 1
            return total
        if self._small:
            total = 0
            for word, weight, plain in self._small:
                start = max(0, consumed - len(word) + 1)
                if plain:
                    total += weight * data.count(word, start)
                elif len(word) <= 256:
                    while (start := data.find(word, start)) >= 0:
                        total += weight
                        start += 1
                        cap -= 1
                        if cap < 0:
                            return None
                else:
                    return None
            return total
        return None

    def count(self, data: bytes) -> int:
        """Number of all occurrences, counting duplicates and overlaps."""
        data = self._check(0, data)
        if len(data) < self._longest and len(self._unique) == 1:
            return 0
        if not data or not self._unique:
            return 0
        if self._native and (len(data) >= 96 or len(self._unique) == 1):
            answer = self._native_count(data, 0)
            if answer is not None:
                return answer
        return self._scan(0, data)[1]

    def step(self, state: int, data: bytes) -> tuple[int, int]:
        """Return next state and count of matches ending anywhere in data."""
        data = self._check(state, data)
        if not data or not self._unique:
            return state, 0
        width = self._longest
        if self._native and len(data) >= max(160, 8*width):
            # Only the first width-1 endpoints can cross the old boundary.
            consumed = width-1 if state else 0
            count = self._native_count(data, consumed)
            if count is not None:
                if consumed:
                    count += self._scan(state, data[:consumed])[1]
                # All possible suffix states fit in the last width bytes.
                return self._scan(0, data[-width:])[0], count
        return self._scan(state, data)

    def repeat(self, state: int, data: bytes, copies: int) -> tuple[int, int]:
        """Apply a chunk repeatedly without constructing the repeated bytes."""
        data = self._check(state, data)
        if type(copies) is not int:
            raise TypeError("copies must be an integer")
        if copies < 0:
            raise ValueError("negative copy count")
        total = 0
        while copies:
            nxt, count = self.step(state, data)
            if nxt == state:
                return state, total + count * copies
            state = nxt
            total += count
            copies -= 1
        return state, total

    def _states(self, state, data):
        rows = self._rows
        if rows is not None:
            for c in data:
                state = rows[state][c]
                yield state
        else:
            edges, fail = self._edges, self._fail
            for c in data:
                while state and c not in edges[state]:
                    state = fail[state]
                state = edges[state].get(c, 0)
                yield state

    def _matches(self, state, data, offset):
        links, ends, widths = self._link, self._ends, self._widths
        for end, at in enumerate(self._states(state, data), offset+1):
            if not ends[at]:
                at = links[at]
            while at:
                start = end - widths[at]
                for ident in ends[at]:
                    yield start, end, ident
                at = links[at]

    def _anchored(self, data, offset):
        width, anchor = self._longest, self._anchor
        get, ends = self._unique.get, self._ends
        i = 0
        if width == len(anchor):
            ids = ends[get(anchor)]
            while (i := data.find(anchor, i)) >= 0:
                for ident in ids:
                    yield offset+i, offset+i+width, ident
                i += 1
            return
        while (i := data.find(anchor, i)) >= 0:
            for ident in ends[get(data[i:i+width], 0)]:
                yield offset+i, offset+i+width, ident
            i += 1

    def _filtered(self, data, offset):
        get, ends = self._unique.get, self._ends
        width = self._longest
        for base, flags in self._candidate_blocks(data):
            if flags is None:
                # All earlier starts, even those crossing this boundary,
                # were already processed with full-width lookahead.
                yield from self._matches(0, memoryview(data)[base:], offset+base)
                return
            i = 0
            while (i := flags.find(1, i)) >= 0:
                pos = base + i
                for ident in ends[get(data[pos:pos+width], 0)]:
                    yield offset+pos, offset+pos+width, ident
                i += 1

    def _few(self, data, offset):
        # Merge a bounded number of overlapping native search streams. If
        # the heap turns busy, finish the current end position and resume
        # the automaton at exactly the matching suffix beyond that byte.
        queue = []
        for word, node in self._unique.items():
            i = data.find(word)
            if i >= 0:
                queue.append((i+len(word), i, node))
        heapify(queue)
        cap = 8 + len(data)//64
        while queue:
            end, start, node = heappop(queue)
            ids = self._ends[node]
            for ident in ids:
                yield offset+start, offset+end, ident
            w = self.patterns[ids[0]]
            i = data.find(w, start+1)
            if i >= 0:
                heappush(queue, (i+len(w), i, node))
            cap -= 1
            if cap < 0 and queue and queue[0][0] > end:
                state = self._scan(0, data[max(0, end-self._longest):end])[0]
                yield from self._matches(state, memoryview(data)[end:], offset+end)
                return

    def find_from(self, state: int, data: bytes, *, offset: int = 0
                  ) -> Iterator[tuple[int, int, int]]:
        """Matches ending in data. Crossing starts can be less than offset."""
        data = self._check(state, data)
        if type(offset) is not int:
            raise TypeError("offset must be an integer")
        if not data or not self._unique:
            return iter(())
        if not state and self._longest <= 256:
            if self._anchor and (len(self._unique) == 1
                                 or data.count(self._anchor, 0, 512) <= 24):
                return self._anchored(data, offset)
            if self._lanes and len(data) >= 512:
                return self._filtered(data, offset)
            if self._small and len(data) >= 256:
                return self._few(data, offset)
        return self._matches(state, data, offset)

    def finditer(self, data: bytes) -> Iterator[tuple[int, int, int]]:
        """Iterate (start, end_exclusive, pattern_id) in end/start/ID order."""
        return self.find_from(0, data)
