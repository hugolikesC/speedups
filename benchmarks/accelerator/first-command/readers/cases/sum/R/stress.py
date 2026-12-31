"""Synthetic four-field tables for testing compact JSON readers."""

import json


def _compact(tables):
    return json.dumps(tables, separators=(",", ":")).encode("ascii")


def _digits(i):
    return [i % 12 - 2, i // 12 % 12 - 2, i // 144 % 12 - 2, i // 1728 - 2]


def _balances(i):
    unit = 10 ** (i % 7)
    return [-unit, unit - 1, 1000000 - i, i - 1000000]


def cases():
    spaced = (
        b' \r\n{ "\\u0062lue"\t: [ [ -0, -0, -0, -0 ] ],\r\n'
        b'  "re\\u0064" : [ [-1000000, 1000000, 0, -7] ] }\t\n'
    )
    dense = {
        "red": [_digits(i) for i in range(16384)],
        "blue": [_digits(20735 - i) for i in range(4097)],
    }
    wide = {
        "blue": [_balances(i) for i in range(1025)],
        "red": [_balances(i) for i in range(32, -1, -1)],
    }
    prefix = b'{"blue":[],"red":['
    row = b'[1,2,3,4],'
    return (
        ("empty", b'{"red":[],"blue":[]}', {"red": [], "blue": []}),
        ("spaced", spaced, {"blue": [[0, 0, 0, 0]], "red": [[-1000000, 1000000, 0, -7]]}),
        ("dense", _compact(dense), dense),
        ("wide", _compact(wide), wide),
        ("unfinished", b'{"red":[],"blue":[]', None),
        ("padded", prefix + row * 4095 + b'[1,2,3,-01]]}', None),
        ("oversize", prefix + row * 16384 + b'[1,2,3,4]]}', None),
        ("overflow", prefix + b'[1,2,3,-1' + b'0' * 255 + b'1]]}', None),
    )
