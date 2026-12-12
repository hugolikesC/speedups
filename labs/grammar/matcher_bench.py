"""Generated input comparisons. The matcher guide gives column definitions."""
from collections import Counter
from random import Random
from statistics import median
from time import process_time_ns

if __package__:
    from .matcher import Matcher
else:
    from matcher import Matcher


def timed(f):
    samples = []
    for _ in range(5):
        t = process_time_ns()
        f()
        samples.append(process_time_ns() - t)
    return round(median(samples)/1000)


def overlap(freq, data):
    hits = 0
    for word, copies in freq.items():
        i = 0
        while (i := data.find(word, i)) >= 0:
            hits += copies
            i += 1
    return hits


def field_lookup(freq, data):
    hits = i = 0
    while (i := data.find(b'item', i)) >= 0:
        hits += freq.get(data[i:i+8], 0)
        i += 1
    return hits


def run():
    rng = Random(3049)
    buf = bytearray(rng.randbytes(32768))
    words = []
    while len(words) < 512:
        key = rng.randbytes(6)
        if key[0] not in key[1:]:
            words.append(key)
    for i in range(64):
        buf[512*i:512*i+6] = words[7*i]
    raw = bytes(buf)
    fields = [b'item%04d'%i for i in range(512)]
    records = b''.join((b'item%04d,'%rng.randrange(1024))+b'_'*23 for _ in range(1024))
    motif = b'abababbabaababbaba'
    subs = [motif[p:p+k] for p in range(5) for k in range(1,14)]
    for name, keys, data in [
        ('few', words[:4], raw), ('middle', words[:24], raw),
        ('many', words, raw), ('fields', fields, records),
        ('overlap', subs, motif*512),
    ]:
        freq, m = Counter(keys), Matcher(keys)
        n = overlap(freq, data)
        candidates = [lambda: overlap(freq, data)]
        if name != 'overlap':
            assert all(w[0] not in w[1:] for w in keys)
            width = len(keys[0])
            candidates.extend([
                lambda: sum(data.count(w)*k for w,k in freq.items()),
                lambda: sum(freq.get(data[i:i+width], 0)
                            for i in range(len(data)-width+1))
            ])
        if name == 'fields':
            candidates.append(lambda: field_lookup(freq, data))
        candidates.extend([lambda: m._scan(0, data)[1], lambda: m.count(data),
                           lambda: m.step(0, data)[1],
                           lambda: sum(1 for _ in m.finditer(data))])
        assert all(f() == n for f in candidates)
        print(name, n, timed(lambda: Matcher(keys)), *(timed(f) for f in candidates))


if __name__ == "__main__":
    run()
