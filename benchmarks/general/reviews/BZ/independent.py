"""Independent editable scans. An optional argument names the reviewed module."""

from dataclasses import dataclass
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from sys import argv


@dataclass
class Cost:
    zero: int = 0
    put: int = 0
    raw_move: int = 0
    state_move: int = 0
    calls: int = 0
    export: int = 0
    seeds: int = 0
    peeks: int = 0
    probes: int = 0
    moves: int = 0
    scans: int = 0

    def writes(self):
        return self.zero + self.put + self.raw_move + self.state_move + self.calls + self.export

    def reads(self):
        return self.writes() - self.zero + self.seeds + self.peeks


class Replay:
    """Keep the old answer intact and produce only the changed middle."""

    def __init__(self, step, initial, data, capacity, mode="double"):
        assert mode in ("each", "control", "double")
        self.mode, self.step, self.initial = mode, step, initial
        self.raw = memoryview(bytearray(capacity))
        self.tmp = memoryview(bytearray(capacity))
        self.n = self.cut = len(data)
        self.raw[:self.n] = data
        self.c = Cost(zero=2*capacity, put=self.n, export=self.n)
        self._run(0, self.n, initial)
        self.out = bytes(self.tmp[:self.n])

    def snapshot(self):
        return self.out

    def _pieces(self, lo, hi):
        # Logical interval and displacement in raw storage.
        if lo < min(hi, self.cut):
            yield lo, min(hi, self.cut), 0
        if max(lo, self.cut) < hi:
            yield max(lo, self.cut), hi, len(self.raw)-self.n

    def _run(self, lo, hi, state):
        step, raw, tmp = self.step, self.raw, self.tmp
        self.c.calls += hi-lo
        for start, stop, shift in self._pieces(lo, hi):
            self.c.scans += 1
            for p in range(start, stop):
                state = step(state, raw[p+shift])
                tmp[p] = state
        return state

    def _rewrite(self, a, b, patch):
        change = len(patch) - (b-a)
        if change:
            space = len(self.raw)-self.n
            if self.mode == "each":
                src, dst, count = b, b+change, self.n-b
                self.cut = self.n+change
            else:
                if self.cut > b:
                    src, dst, count = b, b+space, self.cut-b
                else:
                    src, dst, count = self.cut+space, self.cut, max(0, a-self.cut)
                self.cut = a+len(patch)
            if count and dst != src:
                self.raw[dst:dst+count] = self.raw[src:src+count]
                self.c.raw_move += count
                self.c.moves += 1
            self.n += change
        data = memoryview(patch)
        for start, stop, shift in self._pieces(a, a+len(patch)):
            self.raw[start+shift:stop+shift] = data[start-a:stop-a]
        self.c.put += len(data)

    def _extend(self, start, b, state):
        # The dense competitor checks every byte in one contiguous loop.
        if self.mode == "each":
            self.c.scans += 1
            for t in range(1, self.n-start+1):
                p = start+t-1
                state = self.step(state, self.raw[p])
                self.tmp[p] = state
                if state == self.out[b+t-1]:
                    break
            self.c.calls += t
            self.c.peeks += t
            self.c.probes += t
            return t

        done, width = 0, 1
        while start+done < self.n:
            if self.mode == "control":
                end = min(self.n, start+done+width)
                if start+done < self.cut < end:
                    end = self.cut
                width *= 4
            else:
                # Probe at logical distances 1, 2, 4, ... even across the gap.
                end = min(self.n, start+max(1, 2*done))
            state = self._run(start+done, end, state)
            done = end-start
            self.c.peeks += 1
            self.c.probes += 1
            if state == self.out[b+done-1]:
                break
        return done

    def edit(self, a, b, patch):
        old = memoryview(self.out)
        state = old[a-1] if a else self.initial
        self.c.seeds += int(a > 0)
        suffix = b < self.n
        if suffix:
            boundary = old[b-1] if a != b else state
            self.c.seeds += int(a != b)
        self._rewrite(a, b, patch)
        start = a+len(patch)
        state = self._run(a, start, state)
        repaired = 0
        if suffix:
            self.c.probes += 1
            if state != boundary:
                repaired = self._extend(start, b, state)
        self.out = b"".join((old[:a], self.tmp[a:start+repaired], old[b+repaired:]))
        self.c.export += self.n
        return self.out


def weekday(day, token):
    # High bit sets a fixed weekday. All other entries advance by a duration.
    return ((token & 127) if token >= 128 else day+token) % 7


def scenarios(n=2048):
    data = bytes(128+i%7 if i%16 == 15 else 1+i%5 for i in range(n))
    edits = []
    for i in range(16):
        j = 400+(3*i)%25
        edits.extend(((j, j, bytes([i%5+1])), (j+3, j+4, b"")))
    yield "cluster", data, edits

    # A rotating tail of 512 scheduled events, while the historical prefix stays.
    edits = []
    for i in range(16):
        edits.extend(((n-512, n-511, b""), (n-1, n-1, bytes([i%5+1]))))
    yield "rotate", data, edits

    # One insert puts the gap immediately before a fixed date.
    data = b"\x01"*86 + b"\x80" + data[87:]
    yield "clipped", data, [(86, 86, b"\x01")] + [
        (0, 1, bytes([2-i%2])) for i in range(16)
    ]
    edits = [(0, 1, bytes([2-i%2])) for i in range(16)]
    yield "unanchored", b"\x01"*n, edits
    yield "fifth", b"\x01"*5 + b"\x80" + data[6:], edits


def reference(step, data):
    state = 3
    result = bytearray()
    for token in data:
        state = step(state, token)
        result.append(state)
    return bytes(result)


def trial(peer, data, edits, capacity, step=weekday):
    counters = {}

    def measured(tag):
        counters[tag] = 0

        def call(state, token):
            counters[tag] += 1
            return step(state, token)
        return call

    methods = {tag: Replay(measured(tag), 3, data, capacity, tag)
               for tag in ("each", "control", "double")}
    if peer:
        methods["peer"] = peer.Repair(measured("peer"), 3, data, capacity)
    history = []
    want = reference(step, data)
    for name, method in methods.items():
        result = method.snapshot()
        assert type(result) is bytes and result == want
        history.append((result, want))
        assert method.c.writes() == 2*capacity + 3*len(data)
        assert method.c.calls == counters[name] == len(data)
        method.c = type(method.c)()
        counters[name] = 0

    for a, b, patch in edits:
        assert 0 <= a <= b <= len(data)
        data = data[:a]+patch+data[b:]
        assert len(data) <= capacity
        want = reference(step, data)
        for name, method in methods.items():
            result = method.edit(a, b, patch)
            assert type(result) is bytes and result == want
            history.append((result, want))
            assert method.c.calls == counters[name]
            right = capacity-len(data)+method.cut
            assert bytes(method.raw[:method.cut])+bytes(method.raw[right:]) == data
        if peer:
            p, c = methods["peer"].c, methods["control"].c
            assert (p.calls, p.probes, p.raw_move) == (c.calls, c.probes, c.raw_move)
            assert p.writes()-c.writes() == p.reads()-c.reads() == p.state_move
    return {name: engine.c for name, engine in methods.items()}, history


def verify(peer, data, edits, capacity, step=weekday):
    counts, saved = trial(peer, data, edits, capacity, step)
    assert all(answer == expected for answer, expected in saved)
    return counts


def small(peer):
    # Establish every cut on a short noncommutative stream, including full
    # storage. Then try every deletion interval and patch through two bytes.
    count = 0
    patches = [bytes(p) for k in range(3) for p in product((0, 255), repeat=k)]
    for cut in range(6):
        data = b"\x80\x01\x02\x83\x01"
        for a in range(6):
            for b in range(a, 6):
                for patch in patches:
                    capacity = max(5, 5-(b-a)+len(patch))
                    if cut:
                        initial = data[:cut-1]+data[cut:]
                        setup = [(cut-1, cut-1, data[cut-1:cut])]
                    else:
                        initial = b"\xff"+data
                        capacity = max(capacity, 6)
                        setup = [(0, 1, b"")]
                    final = 5-(b-a)+len(patch)
                    verify(peer, initial, setup+[(a, b, patch), (0, final, b"")], capacity)
                    count += 1
    verify(peer, b"", [(0, 0, b"")], 0)
    return count


def clipped_family(peer):
    for p in range(1, 6):
        width = 4**p
        q = (width-1)//3 + 1
        data = b"\x01"*q + b"\x80" + b"\x01"*(4*width-1)
        edits = [(q, q, b"\x01"), (0, 1, b"\x02")]
        costs = verify(peer, data, edits, len(data)+2)
        # Remove two calls for the gap-setting edit and one for the changed token.
        assert costs["each"].calls-3 == q+1
        assert costs["control"].calls-3 == q+4*width
        assert costs["double"].calls-3 == 1 << q.bit_length()


def main(path=None):
    peer = None
    if path:
        source = spec_from_file_location("reviewed", path)
        peer = module_from_spec(source)
        source.loader.exec_module(peer)
    clipped_family(peer)
    print(small(peer), "cut/interval/patch combinations, empty input and five gap cases passed")
    print("case edits mode put raw state calls export writes reads seeds peeks probes moves scans")
    for name, data, edits in scenarios():
        for mode, c in verify(peer, data, edits, 2112).items():
            print(name, len(edits), mode, c.put, c.raw_move, c.state_move, c.calls,
                  c.export, c.writes(), c.reads(), c.seeds, c.peeks, c.probes,
                  c.moves, c.scans)


if __name__ == "__main__":
    main(*argv[1:])
