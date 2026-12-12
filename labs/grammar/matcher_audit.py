"""Verify all incoming states and both archive folds, then time literal reuse."""
from collections import Counter
from random import Random

if __package__:
    from . import phrases, prefix
    from .matcher import Matcher
    from .matcher_bench import overlap, timed
    from .matcher_sync import Literal, SharedLiterals
else:
    import phrases
    import prefix
    from matcher import Matcher
    from matcher_bench import overlap, timed
    from matcher_sync import Literal, SharedLiterals

if not __debug__:
    raise RuntimeError("enable assertions")


class Sparse(Matcher):
    _MAX_ROWS = 0
    _BLOCK = 67


def fixtures():
    rng = Random(819)
    binary = rng.randbytes(1051)
    yield [], binary
    yield [b'a', b'aa', b'aba', b'ba', b'aaaba', b'aba'], b'ababa' * 112
    yield [b'xy', b'xyy', b'yz', b'xyxz', b'\xff', b'zz', b'xy'], b'yz'+binary+b'xy'
    tags = [b'tag:' + bytes([i]) for i in range(28)]
    yield tags + tags[:3], tags[0][2:] + binary + b''.join(tags)
    fixed = [bytes((i, 0, i+1, 1)) for i in range(24)]
    yield fixed + fixed[:2], fixed[-1][1:] + binary + b''.join(fixed)
    yield fixed + fixed[:2], fixed[0]*150 + binary
    other = [bytes((i, 0, i+1)) + b'A'*(i % 4) for i in range(28)]
    yield other + other[-3:], other[1][1:] + binary + b''.join(other)


def states(m):
    # The trie prefix itself witnesses its own state, including nonterminals.
    witness = {b'': 0}
    for word in m.patterns:
        seq = list(m._states(0, word))
        assert len(seq) == len(word)
        for j, q in enumerate(seq, 1):
            assert witness.setdefault(word[:j], q) == q
    assert len(witness) == m.state_count
    assert set(witness.values()) == set(range(m.state_count))
    return witness


def terminal_counts(m, q, block):
    # Check all suffix emissions without using precomputed scalar weights.
    seen = [0]*len(m.patterns)
    n = 0
    for t in m._states(q, block):
        n += 1
        while t:
            for j in m._ends[t]:
                assert m._widths[t] == len(m.patterns[j])
                seen[j] += 1
            t = m._link[t]
    assert n == len(block)
    return seen


def audit(m, data):
    witness = states(m)
    entry = next(reversed(witness.values()))
    prepared = Literal(m, data, entry=entry)
    cache = SharedLiterals(m, max_entries=1)
    parts = [(), (b'',)]
    inventory = Counter(m.patterns)
    for left in reversed(witness):
        q = witness[left]
        joined = left + data
        finish = next(witness[joined[len(joined)-k:]]
                      for k in range(m._longest, -1, -1)
                      if joined[len(joined)-k:] in witness)
        expected = overlap(inventory, joined) - overlap(inventory, left)
        assert m.step(q, data) == (finish, expected)
        assert prepared.step(q) == cache.step(q, data) == (finish, expected)
        counts = terminal_counts(m, q, data)
        actual = [overlap({w: 1}, joined) - overlap({w: 1}, left) for w in m.patterns]
        assert counts == actual and sum(counts) == expected
        # Include empty strings, terminals at branches, repeated words and
        # a repeated large label entered from every dictionary state.
        parts.extend([(left,), (left, data), (left, data, b'yz'), (left, data)])
    if m.patterns:
        assert (cache.misses, cache.hits) == (1, len(witness)-1)
    rows = [b''.join(row) for row in parts]
    answers = [overlap(inventory, r) for r in rows]
    for archive in (phrases.Archive(phrases.encode_parts(parts)),
                    prefix.Archive(prefix.encode(rows))):
        for worker in (m, SharedLiterals(m), SharedLiterals(m, max_bytes=1)):
            assert archive.counts(worker) == answers
            assert archive.count(worker) == sum(answers)
    return len(witness), len(rows)


def controls():
    m = Matcher([b'aba', b'ba', b'aba', b'a'])
    n = 10**14
    encoded = phrases.encode_runs([[(b'ab', n)], [], [(b'ab', n)]])
    a = phrases.Archive(encoded, max_materialize=0)
    assert a.counts(m) == [4*n-3, 0, 4*n-3]
    assert a.count(SharedLiterals(m)) == 8*n-6
    assert m.repeat(0, b'ab', n)[1] == 4*n-3
    cache = SharedLiterals(m, max_bytes=6, max_entries=2, minimum=0)
    for part in (b'b', b'ba', b'abab', b'abab', b'caba', b'abab'):
        for state in range(m.state_count):
            assert cache.step(state, part) == m.step(state, part)
            assert cache.stored_bytes <= 6
    assert cache.misses == 3
    cache.clear()
    assert not (cache.hits or cache.misses or cache.stored_bytes)
    for bad, exc in ((lambda: Literal(m, b'ab'), ValueError),
                     (lambda: Literal(m, b'aba').step(False), TypeError),
                     (lambda: SharedLiterals(m, minimum=-1), ValueError),
                     (lambda: SharedLiterals(m).step(-1, b'abc'), ValueError)):
        try:
            bad()
        except exc:
            pass
        else:
            raise AssertionError("invalid input accepted")


def benchmark():
    rng = Random(8217)
    heads = [b'h%03d'%i for i in range(48)]
    block = b'R' + rng.randbytes(8190) + b'T'
    words = [h + b'R' for h in heads] + [block[1:6]]*2 + [b'T!']
    matcher = Matcher(words)
    incoming = [matcher.step(0, h)[0] for h in heads]
    assert len(set(incoming)) == len(heads)

    def plain():
        return sum(matcher.step(q, block)[1] for q in incoming)

    def reuse():
        plan = Literal(matcher, block)
        return sum(plan.step(q)[1] for q in incoming)

    assert plain() == reuse()
    print('48 literal visits, direct and planned us', timed(plain), timed(reuse))
    for shared in (True, False):
        parts = []
        for j, head in enumerate(heads):
            label = block if shared else block[:-2] + bytes([j]) + b'T'
            parts.extend([(head,), (head, label, b'!')])
        rows = [b''.join(x) for x in parts]
        freq = Counter(words)
        truth = [overlap(freq, r) for r in rows]
        for name, archive in [('phrases', phrases.Archive(phrases.encode_parts(parts))),
                              ('prefix', prefix.Archive(prefix.encode(rows)))]:
            wrapped = SharedLiterals(matcher)
            assert archive.counts(wrapped) == archive.counts(matcher) == truth
            assert wrapped.hits == (47 if shared else 0)
            print(name, 'shared' if shared else 'distinct', 'matches', sum(truth),
                  'hits', wrapped.hits, 'direct and cached us',
                  timed(lambda: archive.count(matcher)),
                  timed(lambda: archive.count(SharedLiterals(matcher))))


def run():
    total = records = 0
    for cls in (Matcher, Sparse):
        for patterns, chunk in fixtures():
            n, r = audit(cls(patterns), chunk)
            total += n
            records += r
    controls()
    print('incoming states', total, 'records', records)
    benchmark()


if __name__ == '__main__':
    run()
