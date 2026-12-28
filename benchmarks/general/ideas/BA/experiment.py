"""Exact conjunctions over a shared input. Use start(check), then ask(ids)."""


class Direct:
    def __init__(self, rules):
        self.rules = rules
        # Cumulative logical operations, including cold inputs.
        self.calls = self.visits = self.lookups = self.writes = 0
        self.hints = self.edits = self.probes = self.misses = 0

    def start(self, check):
        self.check = check

    def ask(self, ids):
        return tuple(self._one(u) for u in ids)

    def _one(self, u):
        for p in self.rules[u]:
            self.visits += 1
            self.calls += 1
            if not self.check(p):
                return False
        return True


class Memo(Direct):
    """Share check results and complete rule answers. Optionally try a local hint."""

    def __init__(self, rules, local=False):
        super().__init__(rules)
        self.last = [None] * len(rules) if local else None

    def start(self, check):
        self.check = check
        self.answers = {}
        self.results = {}

    def _test(self, p):
        self.lookups += 1
        result = self.results.get(p)
        if result is None:
            self.calls += 1
            self.writes += 1
            result = self.results[p] = self.check(p)
        return result

    def _one(self, u):
        self.lookups += 1
        answer = self.answers.get(u)
        if answer is not None:
            return answer
        hint = None
        if self.last is not None:
            self.hints += 1
            hint = self.last[u]
        veto = None
        if hint is not None and not self._test(hint):
            veto = hint
        else:
            for p in self.rules[u]:
                self.visits += 1
                if p != hint and not self._test(p):
                    veto = p
                    break
        if self.last is not None:
            self.edits += 1
            self.last[u] = veto
        self.writes += 1
        self.answers[u] = veto is None
        return veto is None


class Common(Memo):
    """Factor out universally required checks, swapping a veto to the front."""

    def __init__(self, rules):
        counts = {}
        for rule in rules:
            for p in rule:
                counts[p] = counts.get(p, 0) + 1
        self.front = [p for p in rules[0] if counts[p] == len(rules)] if rules else []
        if self.front:
            rules = tuple(tuple(p for p in row if counts[p] < len(rules))
                          for row in rules)
        super().__init__(rules)

    def start(self, check):
        super().start(check)
        self.allowed = None

    def _one(self, u):
        if self.front:
            self.lookups += 1
            if self.allowed is None:
                self.writes += 1
                self.allowed = True
                for i, p in enumerate(self.front):
                    self.visits += 1
                    self.calls += 1
                    if not self.check(p):
                        self.writes += 1
                        self.allowed = False
                        if i:
                            self.edits += 2
                            self.front[0], self.front[i] = p, self.front[0]
                        break
            if not self.allowed:
                return False
        return super()._one(u)


class Shared(Direct):
    """Broadcast observed failures by mask. Pace speculative retests across users."""

    def __init__(self, rules, stride=4):
        super().__init__(rules)
        self.masks = []
        for rule in rules:
            mask = 0
            for p in rule:
                mask |= 1 << p
            self.masks.append(mask)
        self.stride = stride
        self.last = [None] * len(rules) if stride else None
        self.wait = 0
        self.hit = False

    def start(self, check):
        self.check = check
        self.yes = self.no = 0
        # A missed prediction keeps its remaining cooldown across input changes.
        if self.hit:
            self.wait = 0
        self.hit = False

    def _test(self, p):
        self.calls += 1
        self.writes += 1
        if self.check(p):
            self.yes |= 1 << p
            return True
        self.no |= 1 << p
        return False

    def _one(self, u):
        mask = self.masks[u]
        self.lookups += 1
        blocked = mask & self.no
        if blocked:
            if self.stride:
                # Learn even for a user who ran no callbacks.
                self.edits += 1
                self.last[u] = blocked.bit_length() - 1
            return False
        self.lookups += 1
        if mask & self.yes == mask:
            return True

        eligible = self.stride
        for p in self.rules[u]:
            self.visits += 1
            self.lookups += 1
            if self.yes & (1 << p):
                continue
            # Try once, even if the budget returns midway through a long rule.
            if eligible and not self.wait:
                eligible = False
                self.hints += 1
                h = self.last[u]
                if h is not None and h != p:
                    self.lookups += 1
                    if not self.yes & (1 << h):
                        self.probes += 1
                        self.wait = self.stride
                        self.hit = not self._test(h)
                        if self.hit:
                            return False
                        self.misses += 1
                        self.edits += 1
                        self.last[u] = None
            if self.wait:
                self.wait -= 1
            if not self._test(p):
                if self.stride:
                    self.edits += 1
                    self.last[u] = p
                return False
        return True


def scenarios():
    # Input is one small bit field. A set bit denotes a failed check.
    # Rotate the leading user independently of the identity of the veto.
    local = tuple(tuple((u + d) % 64 for d in range((2, 4, 8, 16)[u % 4]))
                  for u in range(64))
    common = tuple(row + tuple(range(64, 72)) for row in local)
    # Eight equally frequent vetoes. Four runs of each, eight inputs per run.
    runs = tuple(1 << (64 + (t // 8) % 8) for t in range(256))
    yield "runs", common, runs
    yield "cycle", common, tuple(1 << (64 + t % 8) for t in range(64))
    yield "pass", common, (0,) * 16

    # Detailed subscriptions require seven of eight fields. Two are missing.
    # Lightweight status subscriptions succeed or fail independently of those.
    overlap = tuple((72 + u // 8 % 4,) if u % 8 == 0 else
                    row + tuple(64 + i for i in range(8) if i != (u + u // 8) % 8)
                    for u, row in enumerate(local))
    yield "overlap", overlap, tuple(
        (1 << (64 + t // 8 % 8)) | (1 << (64 + (t // 8 + 3) % 8)) |
        (1 << (72 + t % 4)) for t in range(128))

    # Four cohorts, with one admitting everyone and three rejecting everyone.
    grouped = tuple(row + (64 + u % 4,) for u, row in enumerate(local))
    yield "mixed", grouped, tuple((15 ^ (1 << (t // 8 % 4))) << 64 for t in range(64))

    # The old veto passes just as the leading check begins to fail.
    pairs = tuple((2 * u, 2 * u + 1) for u in range(64))
    odd = sum(1 << row[1] for row in pairs)
    yield "flip", pairs, (odd, odd >> 1) * 16


def batches(t):
    start = (t % 8) * 7
    order = tuple((start + u) % 64 for u in range(64))
    return (), order[:1], order[:7], order[:23], order + order[:3], order[:2]


def trial(rules, inputs):
    engines = (Direct(rules), Memo(rules), Memo(rules, True), Common(rules),
               Shared(rules, 0), Shared(rules))
    replies = 0
    for t, failed in enumerate(inputs):
        for engine in engines:
            engine.start(lambda p, x=failed: not (x & (1 << p)))
        before = [e.calls for e in engines]
        for group in batches(t):
            replies += len(group)
            answers = [e.ask(group) for e in engines]
            assert all(a == answers[0] for a in answers)
            # Also check the bound at every request boundary.
            _, b, _, _, plain, paced = [e.calls - c for e, c in zip(engines, before)]
            assert plain <= b and paced <= b + (b + 3) // 4
    return replies, engines


def main():
    print("case inputs outputs edges method calls visits lookups writes hints edits probes misses")
    for name, rules, inputs in scenarios():
        replies, engines = trial(rules, inputs)
        for method, e in zip(("direct", "memo", "local", "common", "mask", "paced"), engines):
            print(name, len(inputs), replies, sum(map(len, rules)), method, e.calls,
                  e.visits, e.lookups, e.writes, e.hints, e.edits, e.probes, e.misses)


if __name__ == "__main__":
    main()
