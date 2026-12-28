"""Replay single-bit edits, either incrementally or in packed time lanes."""

from dataclasses import dataclass
from heapq import heappop, heappush
from operator import and_, or_, xor


LANES = 32


@dataclass
class Work:
    gates: int = 0       # one heap push and one pop per evaluation
    edges: int = 0       # outgoing references visited, including duplicate notices
    notices: int = 0     # changed nodes notifying successors, including sinks
    peak: int = 0        # maximum pending heap length
    probes: int = 0      # queued items inspected for the guard
    updates: int = 0     # guard dictionary assignments
    keys: int = 0        # guard dictionary entries discarded
    first: int = 0       # first effective source fan-outs, even on rejection
    credit: int = 0      # guaranteed edge visits avoided in accepted chunks
    packs: int = 0
    replay: int = 0      # extra queue passes in items, also saved old bits
    flips: int = 0       # packed input suffix masks applied
    packed_gates: int = 0
    commits: int = 0     # temporary time words reduced to final bits
    watches: int = 0     # all requested answer bits, excluding receipts
    extracts: int = 0    # answer bits extracted from tagged time words


class Circuit:
    """Inputs come first, then binary AND, OR, XOR gates in topological order."""

    def __init__(self, inputs, gates):
        self.start = len(inputs)
        self.gates = gates
        self.state = list(inputs)
        self.users = [[] for _ in range(self.start + len(gates))]
        for i, (op, a, b) in enumerate(gates, self.start):
            self.state.append(op(self.state[a], self.state[b]))
            self.users[a].append(i)
            self.users[b].append(i)
        self.pending = []
        self.queued = [False] * len(self.state)
        self.work = Work()

    def _notify(self, node):
        self.work.notices += 1
        self.work.edges += len(self.users[node])
        for child in self.users[node]:
            if not self.queued[child]:
                self.queued[child] = True
                heappush(self.pending, child)
        if len(self.pending) > self.work.peak:
            self.work.peak = len(self.pending)

    def _one(self, edit):
        source, value, watch = edit
        state = self.state
        old = state[source]
        if old != value:
            state[source] = value
            self._notify(source)
            while self.pending:
                i = heappop(self.pending)
                self.queued[i] = False
                op, a, b = self.gates[i - self.start]
                self.work.gates += 1
                result = op(state[a], state[b])
                if state[i] != result:
                    state[i] = result
                    self._notify(i)
        self.work.watches += len(watch)
        return old, tuple(state[i] for i in watch)

    def _worth_packing(self, queue, lo, hi):
        # Repeated effective flips of one input definitely repeat its fan-out.
        if hi - lo < 4:
            return False
        latest = {}
        first = credit = reads = 0
        w = self.work
        for j in range(lo, hi):
            src, value, watch = queue[j]
            reads += len(watch)
            prev = latest.get(src)
            if prev is None:
                if value == self.state[src]:
                    continue
                first += len(self.users[src])
            elif prev == value:
                continue
            else:
                credit += len(self.users[src])
            latest[src] = value
            w.updates += 1
        w.probes += hi - lo
        w.keys += len(latest)
        w.first += first
        # Require at least half the input-edge visits to disappear. A single
        # broad edit can otherwise dwarf the reuse from a small hot source.
        if credit < first or credit < hi - lo + reads:
            return False
        w.credit += credit
        return True

    def _packed(self, queue, lo, hi, answers):
        state, w = self.state, self.work
        last = hi - lo - 1
        tag = 1 << (hi - lo)
        full = tag - 1
        touched, receipts = [], []
        w.packs += 1
        w.replay += hi - lo
        for j in range(lo, hi):
            src, value, _ = queue[j]
            # A value >= 2 is a tagged timeline. Its last lane carries
            # the latest assignment through the still unprocessed suffix.
            code = state[src]
            old = code if code < 2 else (code >> last) & 1
            receipts.append(old)
            if old != value:
                if code < 2:
                    code = tag | (full if old else 0)
                    touched.append(src)
                    self._notify(src)
                # An effective edit toggles every lane at or after this one.
                state[src] = code ^ (tag - (1 << (j - lo)))
                w.flips += 1

        while self.pending:
            i = heappop(self.pending)
            self.queued[i] = False
            op, a, b = self.gates[i - self.start]
            x, y = state[a], state[b]
            # Plain 0 already broadcasts. The high tag cannot affect low bits.
            result = op(full if x == 1 else x, full if y == 1 else y) & full
            w.gates += 1
            w.packed_gates += 1
            # Compare all lanes with the entering state, including brief pulses.
            if result != (full if state[i] else 0):
                state[i] = tag | result
                touched.append(i)
                self._notify(i)

        for lane, old in enumerate(receipts):
            watch = queue[lo + lane][2]
            w.watches += len(watch)
            bits = []
            for i in watch:
                code = state[i]
                if code < 2:
                    bits.append(code)
                else:
                    bits.append((code >> lane) & 1)
                    w.extracts += 1
            answers.append((old, tuple(bits)))
        w.commits += len(touched)
        for i in touched:
            state[i] = (state[i] >> last) & 1

    def run(self, queue, mode="guard"):
        if mode == "direct":
            return tuple(self._one(edit) for edit in queue)
        if mode not in ("packed", "guard"):
            raise ValueError(mode)
        answers = []
        for lo in range(0, len(queue), LANES):
            hi = min(lo + LANES, len(queue))
            if mode == "packed" or self._worth_packing(queue, lo, hi):
                self._packed(queue, lo, hi, answers)
            else:
                for j in range(lo, hi):
                    answers.append(self._one(queue[j]))
        return tuple(answers)


class Model:
    def __init__(self, inputs):
        self.inputs = inputs
        self.gates = []

    def gate(self, op, a, b):
        index = len(self.inputs) + len(self.gates)
        self.gates.append((op, a, b))
        return index

    def fold(self, op, nodes):
        while len(nodes) > 1:
            pairs = zip(nodes[::2], nodes[1::2])
            nodes = [self.gate(op, a, b) for a, b in pairs] + nodes[2 * (len(nodes) // 2):]
        return nodes[0]


def sweep(model, watch):
    # Visit all six-switch settings once, returning to the initial setting.
    queue = []
    for j in range(64):
        a, b = j, (j + 1) % 64
        before, after = a ^ (a >> 1), b ^ (b >> 1)
        src = (before ^ after).bit_length() - 1
        value = model.inputs[src] ^ ((after >> src) & 1)
        queue.append((src, value, watch(j, src)))
    return tuple(queue)


def make_form(count):
    form = Model((0,) * count + tuple(int(j % 5 != 0) for j in range(16 * count)))
    errors = [form.gate(and_, j // 16, count + j) for j in range(16 * count)]
    sections = [form.fold(or_, errors[j:j + 16]) for j in range(0, len(errors), 16)]
    invalid = form.fold(or_, sections)
    return form, sections, invalid


def cases():
    # Conditional form fields. Only the first six sections are being edited.
    large, parts, bad = make_form(48)
    yield "local", large, sweep(large, lambda j, s: (bad, parts[s]))
    form, sections, invalid = make_form(6)
    yield "form", form, sweep(form, lambda j, s: (invalid, sections[s]))

    # Six monochrome overlays. Query hit tests or all 64 pixels after each edit.
    pixels = Model((0,) * 6 + tuple(int((j * 13 + j // 11) % 17 < 7) for j in range(384)))
    image = tuple(pixels.fold(xor, [pixels.gate(and_, s, 6 + 64 * s + p)
                                    for s in range(6)]) for p in range(64))
    yield "overlay", pixels, sweep(pixels, lambda j, s: (image[j], image[63 - j]))
    yield "full-frame", pixels, sweep(pixels, lambda j, s: image)

    # Time-expanded transit graph. Each line enables several departures.
    transit = Model((1,) * 6 + (1,) + (0,) * 7)
    stops = tuple(range(6, 14))
    for t in range(8):
        arrivals = []
        for j in range(8):
            line = (j + 2 * t) % 6
            a = transit.gate(and_, stops[j], line)
            b = transit.gate(and_, stops[j - 1], (line + 1) % 6)
            arrivals.append(transit.gate(or_, a, b))
        stops = tuple(arrivals)
    yield "transit", transit, sweep(transit, lambda j, s: (stops[2], stops[5]))

    # Editing hidden fields, idempotent synchronization, then disjoint changes.
    yield "hidden", form, tuple((6 + j, 1 - form.inputs[6 + j], (invalid,)) for j in range(64))
    yield "no-op", form, tuple((j % 6, 0, (invalid,)) for j in range(64))
    separate = Model((0,) * 64 + (1,))
    ends = [separate.gate(and_, j, 64) for j in range(64)]
    yield "separate", separate, tuple((j, 1, (ends[j],)) for j in range(64))

    # A conservative guard can miss sharing after distinct inputs reconverge.
    parity = Model((0,) * 64)
    root = parity.fold(xor, list(range(64)))
    flags = tuple(parity.gate(xor, root, j) for j in range(64))
    yield "shared-tail", parity, tuple((j, 1, (flags[63 - j],)) for j in range(64))

    # A broad one-off change can dwarf the saving from a hot local switch.
    for name in ("mixed", "indirect"):
        mixed = Model((0, 0) + (1,) * 1027)
        hot = [mixed.gate(and_, 0, 2 + j) for j in range(3)]
        switch = 1 if name == "mixed" else mixed.gate(and_, 1, 2)
        cold = [mixed.gate(and_, switch, 5 + j) for j in range(1024)]
        burst = tuple((0, 1 - j % 2, (hot[j % 3],)) for j in range(31))
        yield name, mixed, burst + ((1, 1, (cold[-1],)),)


def oracle(model, queue):
    state = list(model.inputs)
    replies = []
    for src, value, watch in queue:
        old, state[src] = state[src], value
        nodes = state.copy()
        for op, a, b in model.gates:
            nodes.append(op(nodes[a], nodes[b]))
        replies.append((old, tuple(nodes[i] for i in watch)))
    nodes = state.copy()
    for op, a, b in model.gates:
        nodes.append(op(nodes[a], nodes[b]))
    return tuple(replies), nodes


def demonstrate():
    for name, model, queue in cases():
        expected = oracle(model, queue)
        print(name, "inputs", len(model.inputs), "setup gates", len(model.gates),
              "edits", len(queue))
        for mode in ("direct", "packed", "guard"):
            circuit = Circuit(model.inputs, model.gates)
            replies = circuit.run(queue, mode)
            assert (replies, circuit.state) == expected
            w = circuit.work
            if mode == "direct":
                baseline = w
            assert w.gates <= baseline.gates
            assert w.edges + w.credit <= baseline.edges
            assert baseline.edges - w.edges <= 2 * (baseline.gates - w.gates)
            print(" ", mode, w)
    print("All replies and final states agree.")


if __name__ == "__main__":
    demonstrate()
