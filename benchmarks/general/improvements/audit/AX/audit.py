"""Independent parent-forest checks and bounded tests for checkpoint costs."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import permutations, product
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def point(t, p):
    a, b, c, d, u, v = t
    x, y = p
    return a*x + b*y + u, c*x + d*y + v


def oracle_one(kind, root, nodes, target):
    if kind == "jobs":
        # Each release imposes a lower bound including the remaining work.
        suffix = bound = 0
        while target:
            target, (release, duration) = nodes[target - 1]
            suffix += duration
            bound = max(bound, release + suffix)
        return max(bound, root + suffix)

    if kind == "draft":
        # Visit the newest writes first. The first one per offset wins.
        final = {}
        while target:
            target, (start, replacement) = nodes[target - 1]
            for pos, char in enumerate(replacement, start):
                final.setdefault(pos, char)
        chars = list(root)
        for pos, char in final.items():
            chars[pos] = char
        return "".join(chars)

    assert kind == "drawing"
    # Map the origin and unit basis through local transforms, then the root.
    points = [(0, 0), (1, 0), (0, 1)]
    while target:
        target, transform = nodes[target - 1]
        points = [point(transform, p) for p in points]
    (x, y), (u, v), (s, t) = [point(root, p) for p in points]
    return u-x, s-x, v-y, t-y, x, y


def exact(a, b, where):
    if type(a) is not type(b):
        raise AssertionError((where, type(a), type(b)))
    if type(a) is tuple:
        if len(a) != len(b):
            raise AssertionError((where, len(a), len(b)))
        for i, value in enumerate(a):
            exact(value, b[i], (where, i))
    elif a != b:
        raise AssertionError((where, a, b))


def guarded_chain(root, nodes, wanted):
    """Demonstration for a single chain. Freeze only after a net change."""
    requested = set(wanted)
    saved = {0: root}
    buf = bytearray(root, "ascii")
    frozen = root
    different = copies = 0
    for i, (parent, (start, word)) in enumerate(nodes, 1):
        assert parent == i - 1
        for pos, new in enumerate(word.encode("ascii"), start):
            base = ord(frozen[pos])
            different += (new != base) - (buf[pos] != base)
            buf[pos] = new
        if i in requested:
            if different:
                frozen = buf.decode("ascii")
                copies += 1
                different = 0
            saved[i] = frozen
    return tuple(saved[i] for i in wanted), copies


def main(original, proposed):
    count = 0
    retained = []

    def check(label, payload, keep=False):
        nonlocal count
        kind, root, nodes, wanted = payload
        expected = tuple(oracle_one(kind, root, nodes, i) for i in wanted)
        actual = []
        for method in (original.direct, proposed.improved):
            reply = method(payload)
            exact(reply, expected, (label, method.__name__))
            if keep:
                retained.append((label, reply, expected))
            actual.append(reply)
        count += 1
        return actual[1]

    applications = (
        ("jobs", 7, ((2, 0), (20, 5), (25, 0), (0, 3))),
        ("draft", "abcdef", ((0, "A1"), (1, "23"), (2, "xyzw"), (6, ""))),
        ("drawing", (2, 0, 0, -3, 7, -5),
         ((0, -2, 1, 0, 3, 9), (1, 3, -2, 4, -7, 2),
          (0, 0, 0, 0, 1, 4), (-3, 2, 2, 1, 5, -6))),
    )
    for kind, root, changes in applications:
        for targets in ((), (0, 0, 0)):
            check((kind, targets), (kind, root, (), targets), True)
        # Exhaust every ordered subset of four IDs in every legal forest.
        # Insert root and duplicates without changing first discovery order.
        for parents in product(range(1), range(2), range(3), range(4)):
            nodes = tuple(zip(parents, changes))
            for length in range(5):
                for ids in permutations(range(1, 5), length):
                    q = ids + (0,) + ids[:1] + ids[-1:] if ids else ()
                    answer = check((kind, parents, q), (kind, root, nodes, q))
                    if kind == "draft" and parents == (0, 1, 2, 3):
                        guarded, _ = guarded_chain(root, nodes, q)
                        exact(guarded, answer, ("overlap", q))
        # Cross the dense slot threshold in both shallow and deep forests.
        for high in (64, 65, 257):
            for chain in (False, True):
                nodes = tuple((i if chain else 0, changes[i % 4]) for i in range(high))
                check((kind, high, chain), (kind, root, nodes, (high,)), True)
    print("Forest, threshold and root cases", count)

    width = 8192
    offset = width // 2
    root = (" " * offset + "OPEN").ljust(width)

    def preview(label, words, q):
        nodes = tuple((i, (offset, word)) for i, word in enumerate(words))
        reply = check(label, ("draft", root, nodes, q), True)
        alternative, copies = guarded_chain(root, nodes, q)
        exact(alternative, reply, (label, "guarded"))
        retained.append((label, alternative, reply))
        # Identity is diagnostic only. The contract requires value and type.
        print(label, "targets", len(q), "distinct strings by identity",
              len({id(x) for x in reply}), "guarded identities",
              len({id(x) for x in alternative}), "guarded decodes", copies)
        return reply

    statuses = ("OPEN", "HOLD", "WAIT", "DONE")
    words = tuple(word for word in statuses for _ in range(16))
    order = tuple(range(1, len(words) + 1))
    ascending = preview("confirm forward", words, order)
    descending = preview("confirm backward", words, order[::-1])
    exact(ascending, descending[::-1], "permuted requests")
    # Both writes in each pair change the buffer. Only the second is observed.
    preview("cancel pairs", ("TEMP", "OPEN") * 32, tuple(range(64, 0, -2)))
    preview("new values", tuple(f"{i:04d}" for i in range(32)),
            tuple(range(32, 0, -1)))

    # The target count authorizes a sweep with expensive unrelated ancestors.
    bits = 65536
    release = 1 << (bits - 1)
    nodes = []
    last = 0
    for i in range(1, 257):
        if i % 4:
            nodes.append((last, (release if i == 1 else 0, 1)))
            last = i
        else:
            nodes.append((0, (0, 1)))
    nodes = tuple(nodes)
    q = tuple(range(4, 257, 4))
    forward = check("wide ascending", ("jobs", 0, nodes, q), True)
    backward = check("wide descending", ("jobs", 0, nodes, q[::-1]), True)
    exact(forward, backward[::-1], "permuted job requests")
    # Confirm the branch independently of the result comparison.
    sweeps = tuple(proposed._sweep_jobs(nodes, requests, max(q))
                   for requests in (q, q[::-1]))
    unused = len(nodes) - len(q)
    assert (release + unused).bit_length() == bits
    print("Sweep choices", sweeps, "extra magnitude bits by order",
          tuple(unused * bits if sweep else 0 for sweep in sweeps))

    for label, reply, expected in retained:
        exact(reply, expected, ("retained", label))
    print("Passed", count, "payloads and", len(retained), "saved replies")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Supply the original trial module and the proposed module")
    main(load("original", sys.argv[1]), load("proposed", sys.argv[2]))
