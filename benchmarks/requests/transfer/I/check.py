"""Independent per-frame memo, complete-cell replay and worksheet boundary tests."""

from workload import cases, special


def require(ok, why):
    if not ok:
        raise AssertionError(why)


def valid_input(i, value):
    if 192 <= i < 288 and value is None:
        return True
    for limit, ceiling in ((96, 10000), (192, 5), (288, 10**9), (291, 100000),
                           (309, 600), (317, 10000), (318, 10**12)):
        if i < limit:
            return type(value) is int and 0 <= value <= ceiling
    return False


def compare(actual, expected):
    require(type(actual) is tuple and len(actual) == len(expected), "ordered tuple")
    require(all(type(a) is type(b) and a == b for a, b in zip(actual, expected)),
            "specialist answer")


class Reference:
    def __init__(self, initial, count, compute):
        self.data = list(initial)
        self.count = count
        self.compute = compute

    def read(self, index):
        require(type(index) is int and 0 <= index < len(self.data), "read index")
        return self.data[index]

    def visit(self, q):
        require(type(q) is int and 0 <= q < self.count, "request")
        if q not in self.memo:
            height = 1

            def ask(child):
                nonlocal height
                require(type(child) is int and 0 <= child < q, "descending question")
                answer = self.visit(child)
                height = max(height, 1 + self.heights[child])
                return answer

            value = self.compute(q, self.read, ask)
            require((type(value) is int and abs(value) <= 10**18)
                    or (type(value) in (str, bytes) and len(value) <= 2048)
                    or value is None, "answer type or size")
            require(height <= 24, "call depth")
            self.memo[q] = value
            self.heights[q] = height
        return self.memo[q]

    def apply(self, edits, requests):
        require(type(edits) is dict and type(requests) is tuple and len(requests) <= 200,
                "frame shape")
        for i, value in edits.items():
            require(type(i) is int and 0 <= i < len(self.data) and valid_input(i, value), "edit")
            self.data[i] = value
        self.memo = {}
        self.heights = {}
        return tuple(self.visit(q) for q in requests)


def replay(sample):
    require(type(sample) is tuple and len(sample) == 4, "sample")
    initial, count, compute, frames = sample
    require(type(initial) is tuple and len(initial) == 318, "initial tuple")
    require(all(valid_input(i, value) for i, value in enumerate(initial)), "initial values")
    require(type(count) is int and count == 336 and callable(compute), "questions")
    require(type(frames) is list and 60 <= len(frames) <= 160, "frame count")
    reference = Reference(initial, count, compute)
    sheet = special(initial, count, compute)
    hidden = special(initial, count, compute)
    retained = []
    requested = reached = depth = 0
    seen = set()
    for frame in frames:
        require(type(frame) is tuple and len(frame) == 2, "frame")
        edits, requests = frame
        expected = reference.apply(edits, requests)
        passed = dict(edits)
        actual = sheet.apply(passed, requests)
        require(passed == edits, "mutated edits")
        passed.clear()
        passed[0] = 9999
        compare(actual, expected)
        retained.append((actual, expected))
        requested += len(requests)
        reached += len(reference.memo)
        seen.update(reference.memo)
        depth = max(depth, max(reference.heights.values(), default=0))

        # A second instance saves without displaying, then opens every cell.
        compare(hidden.apply(dict(reversed(tuple(edits.items()))), ()), ())
        for top in (336, 168):
            page = tuple(range(top - 1, top - 169, -1))
            compare(hidden.apply({}, page), tuple(reference.visit(q) for q in page))
    require(2000 <= requested <= 20000 and reached <= 80000, "workload bounds")
    require(len(seen) == count, "question coverage")
    for answer, expected in retained:
        compare(answer, expected)
    return len(frames), requested, reached, depth


def boundaries(sample):
    initial, count, compute, _ = sample
    book = special(initial, count, compute)
    ref = Reference(initial, count, compute)
    setup = [0] * 318
    setup[192:288] = [None] * 96
    setup[0], setup[1] = 2, 1
    setup[288] = 30  # One minute at 30 cents per hour rounds to a cent per page.
    setup[291], setup[294] = 1, 1
    setup[309], setup[317] = 5000, 5
    summary = (12, 108, 204, 308, 316, 333, 334, 335)

    def test(edits, questions, expected):
        compare(ref.apply(edits, questions), expected)
        compare(book.apply(edits, questions), expected)

    start = (2, 2, 2, 3, 2, 5, 0, "within")
    test(dict(enumerate(setup)), summary, start)
    test({96: 1}, summary, start)  # Equal price but a different shared formula.
    test({294: 5}, summary, (10, 6, 6, 7, 4, 11, -6, "over"))
    test({192: 6}, (204,), (6,))
    test({288: 60}, (), ())
    test({}, (108, 204, 108), (10, 6, 10))
    test({192: None}, (333,), (17,))
    test({192: 0}, (333,), (2,))
    test({0: 0, 192: 700}, (204, 108, 12), (0, 0, 0))
    test({95: 2, 191: 1, 287: 12, 316: 2500}, (299, 323, 331, 333), (12, 3, 15, 17))
    test({95: 2, 287: None, 294: 1}, (299, 323, 331, 333), (2, 1, 3, 5))


def main():
    print("seed frames requests reached_pairs depth")
    for seed in (1, 2):
        samples = cases(seed)
        require(type(samples) is dict and tuple(samples) == ("content-rebuild",), "case name")
        sample = samples["content-rebuild"]
        print(seed, *replay(sample))
        boundaries(sample)
        again = cases(seed)["content-rebuild"]
        require(sample[:2] == again[:2] and sample[3] == again[3], "deterministic draw")


if __name__ == "__main__":
    main()
