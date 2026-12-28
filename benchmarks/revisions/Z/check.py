"""Standalone synthetic checks for the revision workload validator."""

from validate import summary_bytes, validate


def reject(function, arg):
    try:
        function(arg)
    except ValueError:
        return
    raise AssertionError("invalid input accepted")


class Integer(int):
    pass


class Blob(bytes):
    pass


class Group(tuple):
    pass


def check_summaries():
    limit = (1 << 128) - 1
    for value in (None, True, False, 0, limit, -limit, bytes(range(128)),
                  (), ((((None, True),),),), ((0,) * 32,) * 2):
        assert summary_bytes(value) == ascii(value).encode("ascii")
    assert summary_bytes((True, (False,))) != summary_bytes((1, (0,)))
    for value in (limit + 1, -limit - 1, bytes(129), 0.0, "x", [1], {},
                  (bytearray(),), Integer(1), Blob(), Group(), (((((1,),),),),),
                  ((0,) * 32, (None,) * 33), ((),) * 65):
        reject(summary_bytes, value)


def documents(count, total):
    # Include empty, repeated and maximum-size snapshots at either total bound.
    size, extra = divmod(total - 196608, count - 2)
    block = b"\xff" * size
    return [bytes(range(256)) * 768, b""] + [
        block + b"x" if i < extra else block for i in range(count - 2)
    ]


class Scan:
    __hash__ = None

    def __call__(self, data):
        return len(data), (data[:128], b"\x00" in data)


class Merge:
    __hash__ = None

    def __call__(self, a, b):
        n, (p, x) = a
        m, (q, y) = b
        return n + m, ((p + q)[:128], x or y)


def check_workloads():
    docs = documents(48, 1_000_000)
    sample = Scan(), Merge(), docs
    expected = [(len(d), (d[:128], d.count(0) > 0)) for d in docs]
    saved = validate(sample)
    assert type(saved) is list and saved == expected
    assert validate({"binary-prefix": sample}) == expected
    upper = documents(88, 8_000_000)
    null = lambda data: None
    combine = lambda a, b: None
    assert validate({"empty-result-test": (null, combine, upper)}) == [None] * 88

    for key in ("solo", "a-b-c-d", "-b", "a--b", "a-B", "a-é", "a-b1", b"a-b"):
        reject(validate, {key: sample})
    for bad in ({}, {"a-b": sample, "c-d": sample}, list(sample), (null, combine),
                (None, combine, docs), (null, False, docs)):
        reject(validate, bad)
    for bad in (tuple(docs), upper[:47], upper + [b""], [bytes(21000)] * 48,
                docs[:-1] + [docs[-1][:-1]], upper[:-1] + [upper[-1] + b"x"],
                [bytes(196609)] + docs[1:], [Blob(docs[0])] + docs[1:],
                [bytearray(docs[0])] + docs[1:]):
        reject(validate, (null, combine, bad))

    reject(validate, (lambda d: (True,), lambda a, b: (1,), docs))
    reject(validate, (lambda d: 0, lambda a, b: Integer(0), docs))
    reject(validate, (lambda d: bytes(129) if d == b"\xff" else None, combine, docs))
    reject(validate, (Scan(), lambda a, b: Merge()(b, a), docs))
    reject(validate, (len, lambda a, b: a + b + (a == 0), docs))
    reject(validate, (len, lambda a, b: a + b + (a > 0 and b > 0 and a + b == 196608), docs))

    def bad_split(a, b):
        if a == b"\x80\x00a" and b == b"\r\n\xff\x00":
            return b""
        return (a + b)[:128]

    reject(validate, (lambda d: d[:128], bad_split, docs))
    del sample, docs
    assert list(map(summary_bytes, saved)) == list(map(summary_bytes, expected))


if __name__ == "__main__":
    check_summaries()
    check_workloads()
    print("checks passed")
