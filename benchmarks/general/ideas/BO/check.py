"""Exhaust splices on short binary strings and replay uninstrumented traces."""

from itertools import product

from experiment import cases, direct, watch


def words(lo, hi):
    return [bytes(t) for n in range(lo, hi + 1) for t in product(b'ab', repeat=n)]


def exhaustive():
    checks = 0
    blocks = words(0, 2)
    needles = words(1, 3)
    for old in words(0, 5):
        for lo in range(len(old) + 1):
            for hi in range(lo, len(old) + 1):
                for block in blocks:
                    new = old[:lo] + block + old[hi:]
                    for key in needles:
                        data = bytearray(old)
                        first, replace = watch(data, data.find, key, len(key))
                        result = replace(lo, hi, block)
                        if (first != old.find(key) or result != new.find(key)
                                or data != new):
                            raise AssertionError((old, key, lo, hi, block, result))
                        checks += 1
    return checks


def traces():
    checks = 0
    for name, original, adapter, key, width, edits in cases():
        streams = []
        for build, opts in ((direct, {}), (watch, {}), (watch, {'cutoff': 33})):
            data = original.copy()
            initial, replace = build(data, adapter(data), key, width, **opts)
            streams.append((initial, replace, data))
        if len({x[0] for x in streams}) != 1:
            raise AssertionError((name, 'initial'))
        for step, edit in enumerate(edits):
            outcomes = [(replace(*edit), data) for _, replace, data in streams]
            if not outcomes[0] == outcomes[1] == outcomes[2]:
                raise AssertionError((name, step))
            checks += 1
    return checks


if __name__ == '__main__':
    print('exhaustive splices', exhaustive(), 'trace edits', traces())
