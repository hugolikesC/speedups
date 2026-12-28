"""Run python3 -B check.py PATH_TO_TRIAL for the parcel allocation checks."""

from importlib.util import module_from_spec, spec_from_file_location
import sys

from workloads import cases, label, special


def oracle(payload):
    _, start, data = payload
    # At every prefix, line B's cumulative count is the whole quota earned.
    earned = start
    routed = 0
    out = bytearray()
    for weight in data:
        earned += weight
        target = earned // 255
        out.append(255 * (target - routed))
        routed = target
    return earned % 255, routed, bytes(out)


def compare(job, methods):
    op, carry, data = job
    assert type(job) is tuple and op == 'screen'
    assert type(carry) is int and 0 <= carry < 255 and type(data) is bytes
    assert len(repr(job)) < 1 << 20
    expected = oracle(job)
    for method in methods:
        result = method(job)
        assert type(result) is tuple and tuple(map(type, result)) == (int, int, bytes)
        assert result == expected, (method.__name__, job)
    return expected


def edges():
    for carry in (0, 1, 127, 254):
        for data in (b'', b'\x00', b'\xff', b'\xff\x00' * 96,
                     bytes(range(256)), b'\x00\x55\xff\x55\xff\x55',
                     b'\x00\x01' * 260, b'\xfe\xff' * 257):
            yield 'screen', carry, data
    for size in (1, 2, 3, 126, 127, 128, 129, 254, 255, 256, 511):
        for rate in (1, 51, 85, 127, 170, 254):
            chunk = bytes([rate]) * size
            yield 'screen', 254, chunk
            yield 'screen', 42, chunk + b'\x00\xff' + chunk + b'\x00' + chunk[:1]
    # One late adjustment invalidates the fixed-ratio assumption.
    yield 'screen', 17, b'\x66' * 523 + b'\x65' + b'\x66' * 48


def main(path):
    spec = spec_from_file_location('parcel_trial', path)
    program = module_from_spec(spec)
    spec.loader.exec_module(program)
    methods = (special, program.direct, program.strong, program.optimized)
    names = label()
    assert type(names) is tuple and len(names) == 2 and names[0] != names[1]
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in names)
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ('ordinary', 'adverse')
        assert jobs == cases(seed)
        for name, job in jobs.items():
            if previous is not None:
                assert job != previous[name]
            result = compare(job, methods)
            rates = set(job[2]) - {0, 255}
            assert (len(rates) == 1) if name == 'ordinary' else (len(rates) > 1)
            print(seed, name, len(job[2]), 'parcels,', result[1], 'to B')
        previous = jobs
    count = 0
    for job in edges():
        compare(job, methods)
        count += 1
    print(count, 'edge checks passed')


if __name__ == '__main__':
    main(sys.argv[1])
