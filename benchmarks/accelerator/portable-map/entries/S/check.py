"""Check complete results, callback order and the limits of safe reuse."""

import candidate


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def compare(reply, expected):
    require(type(reply) is tuple and len(reply) == len(expected), "reply shape")
    for got, want in zip(reply, expected):
        require(type(got) is type(want) and got == want, "value or exact type")


def check(function, items):
    expected = tuple(map(function, items))
    calls = []

    def record(item):
        calls.append(item)
        return function(item)

    compare(candidate.run(record, items), expected)
    require(tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items)), "first occurrence")
    positions = iter(items)
    for item in calls:
        require(item in positions, "extra or reordered call")
    return calls


def forbidden(*args):
    raise AssertionError("comparison, hashing or truth test on an unsupported value")


class HostileType(type):
    __hash__ = __eq__ = __ne__ = __lt__ = forbidden


class Opaque(metaclass=HostileType):
    __hash__ = __eq__ = __ne__ = __lt__ = __bool__ = forbidden


class SubInt(int, metaclass=HostileType):
    __hash__ = __eq__ = __ne__ = __lt__ = forbidden


class SubText(str, metaclass=HostileType):
    __hash__ = __eq__ = __ne__ = __lt__ = forbidden


def unsupported(items):
    calls = []

    def classify(item):
        calls.append(item)
        return type(item) is int

    reply = candidate.run(classify, items)
    compare(reply, tuple(type(item) is int for item in items))
    require(len(calls) == len(items), "missing direct call")
    require(all(x is y for x, y in zip(calls, items)), "wrong direct order")


def errors(items, marker):
    for exception in (KeyError, ValueError, StopIteration):
        calls = []
        failure = exception("test failure")

        def fail(item):
            calls.append(item)
            if item == marker:
                raise failure
            return None

        try:
            candidate.run(fail, items)
        except Exception as error:
            if exception is StopIteration:
                require(type(error) is RuntimeError, "early termination")
            else:
                require(error is failure, "changed exception")
            require(calls[-1] == marker and calls.count(marker) == 1, "continued after failure")
        else:
            raise AssertionError("exception swallowed")


def main():
    require(candidate.run(int, ()) == (), "empty")
    compare(candidate.run(abs, (-4, 7, -4, 0)), (4, 7, 4, 0))
    compare(candidate.run(str, (5,)), ("5",))
    require(len(check(str, (42,) * 8193)) == 1, "constant run")
    collision = (1 << 61) - 1
    keys = (-1, -2, collision, 0, -collision, 1 << 203, 4, 5) * 161
    check(lambda x: (None, False, 0, True, 1)[x % 5], keys)
    check(lambda x: x + 9, keys)
    check(lambda x: x - 9, keys)
    for n in (47, 48, 255, 256, 257, 511, 512, 513):
        check(abs, tuple(range(-n, 0)))
        check(lambda x: None, tuple(i % 5 for i in range(n)))
    # Sampled positions agree even though most of the block is unique.
    misleading = tuple(0 if i % 11 == 0 else i for i in range(256))
    check(str, misleading + (7, 4, 7, 3) * 120 + misleading)

    fresh = tuple(range(5000))
    repeated = tuple(i % 19 for i in range(5120))
    for items in (fresh + repeated, repeated + fresh):
        calls = check(lambda x: (x % 11, x // 5), items)
        require(len(calls) < len(items), "missed repetitive region")
    # Retain 96 common keys while continually introducing 160 new keys.
    churn = tuple(x for i in range(40)
                  for x in tuple(range(160 * i, 160 * i + 128)) + tuple(range(-96, 0))
                  + tuple(range(160 * i + 128, 160 * i + 160)))
    calls = check(abs, churn)
    require(calls.count(-96) == 1, "lost a current hit during compaction")

    short = tuple("rack-%d" % (i % 17) for i in range(977))
    long = tuple("panel " + "x" * 320 + str(i % 9) for i in range(950))
    changing = short + long + tuple("box-%d" % i for i in range(733)) + long[::-1]
    check(lambda x: (len(x), x[-4:]), changing)
    check(lambda x: x[-6:], tuple(x.encode("ascii") for x in changing))
    check(len, tuple("z" * 300 + str(i) for i in range(800)))
    check(len, (b"wood", b"metal", b"paper") * 1009)

    for obj in (True, 1.0, {}, [], Opaque(), SubInt(1), "1", b"1"):
        unsupported((1,) * 8210 + (obj, 1))
    unsupported(("oak",) * 511 + (SubText("oak"),))
    unsupported((b"oak",) * 511 + ("oak",))
    for item in (Opaque(), SubInt(2), SubText("2"), {}, False, -0.0):
        unsupported((item,) * 200)

    errors((0, 1, 2), 1)
    errors((9,) * 523, 9)
    errors(tuple(range(750)), 303)
    errors(tuple(range(13)) * 63 + (77, 11, 3), 77)
    errors((3,) * 77 + (5, True), 5)
    print("PASS")


if __name__ == "__main__":
    main()
