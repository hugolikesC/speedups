"""Regression tests for the complete-document fallback and verdict reuse."""

import sys
from unittest.mock import patch

if __package__:
    from . import differential
    from .engine import Validator
    from .prefix import PrefixGuard
else:
    import differential
    from engine import Validator
    from prefix import PrefixGuard


def require(condition):
    if not condition:
        raise AssertionError("unexpected low-stack verdict or cache state")


def _limits():
    def row(depth, n):
        return (b'{"pad":"' + b'z'*800 + b'","v":' + b'['*depth + b'0' + b']'*depth
                + b',"id":' + str(n).encode() + b'}')

    schema = {'type': 'object'}
    learned, fresh = Validator(schema), Validator(schema, use_layout=False)
    require(learned.validate(row(60, 0)) and learned.validate(row(60, 1)))
    trials = [(row(60, 2), True), (row(63, 3), True), (row(64, 4), False)]
    previous = sys.getrecursionlimit()
    try:
        sys.setrecursionlimit(100)
        for data, expected in trials:
            for validator in (fresh, learned):
                require(validator.validate(data) is expected)
    finally:
        sys.setrecursionlimit(previous)
    for validator in (fresh, learned):
        for data, expected in reversed(trials):
            require(validator.validate(data) is expected)
        require(validator.info()['hits'] == len(trials))
    return 4 * len(trials)


class _OutOfStack:
    def decode(self, text):
        raise RecursionError


def _terminal():
    # Force the fallback even on interpreters with abundant stack space.
    count = 0
    extra = [
        ({'type': 'integer', 'minimum': 1, 'maximum': 20},
         [b'1', b'0', b'1.5', b'10e-1', b'1e', b'1e+', b'-', b'20 0',
          b'01', b'true', b'1e10001', b'9'*257, b'12\t']),
        ({'type': 'object'},
         [b'{}', b'{"x":1,"\\u0078":2}', b'{"x":"\\uD800"}', b'{"x":"\\uD800\\uDC00"}',
          b'{"x":', b'{}{}', b'{"x":"\xff"}', b'{"a":[1,2,3,]}']),
        ({'type': 'array', 'items': {'type': 'integer'}, 'maxItems': 3},
         [b'[1,2,3]', b'[1,2,3,4]', b'[1,2,]', b'[1,2,3', b'[[]]', b'[]']),
    ]
    for schema, inputs in [*extra, *differential.cases(seed=9221)]:
        validator = Validator(schema, cache_bytes=0)
        validator._decoder = _OutOfStack()
        for data in inputs:
            require(validator.validate(data) is differential.oracle(schema, data))
            count += 1
    return count


def _failures():
    validator = Validator({'type': 'integer'})
    with patch.object(validator, '_decoder', _OutOfStack()), \
            patch.object(PrefixGuard, '_check_complete', side_effect=RecursionError):
        try:
            validator.validate(b'7')
        except RecursionError:
            pass
        else:
            raise AssertionError("resource failure was mistaken for a verdict")
    require(validator.info()['entries'] == 0)
    require(validator.validate(b'7') and validator.info()['hits'] == 0)
    with patch.object(validator, '_observe', side_effect=RecursionError):
        require(validator.validate(b'8'))
    require(validator.validate(b'8') and validator.info()['hits'] == 1)
    warmed = Validator({'type': 'object'})
    rows = [b'{"f":"' + b'x'*900 + b'","id":' + str(n).encode() + b'}' for n in range(3)]
    require(warmed.validate(rows[0]) and warmed.validate(rows[1]))
    require(warmed.info()['layouts'] == 1)
    with patch.object(type(warmed._layout), 'match', side_effect=RecursionError):
        require(warmed.validate(rows[2]))
    require(warmed._layout is None)
    return 9


def run():
    return _limits() + _terminal() + _failures()


if __name__ == '__main__':
    print('Stack fallback checks', run())
