"""Shipping pallet requests from a small dispatch depot."""

import json


def cases():
    def pack(command, formula, data, first="", second=""):
        payload = json.dumps(data, separators=(",", ":"))
        return f'["{command}",{first}"{formula}",{second}{payload}]'.encode("ascii")

    gross = pack("sum", "sum(tare+kg*count for count in loads)",
                 {"tare": 22, "kg": 9, "loads": [24, 21, 15]})
    spaces = pack("ranges", "sum((base+gain*x+slots-1)//slots for x in range(n))",
                  {"base": 60, "gain": 6, "slots": 24, "n": 5}, first=" ")
    route = pack("walk", "", [
        ["Rack [A]", "Wrap, lane 2", 'Dock "West"'],
        [[0, 1], [1, 2], [2, 0]],
        {"start": 0, "trips": 3},
    ], second=" ")
    stock = {"zone": "West / empty pallets", "initial": 18,
             "per_shift": {"returned": 4, "loaded": 3}, "shifts": 5}
    balance = pack("step", "", stock, first=" ", second=" ")
    padded = json.dumps(["step", "", stock], separators=(",   ", " : "))

    return (
        ("Loaded pallet mass", gross),
        ("Pallet spaces by day", spaces),
        ("Forklift route with quoted dock", route),
        ("Empty pallet balance by shift", balance),
        ("Extra spaces around stock fields", padded.encode("ascii")),
        ("Escaped letter in mass command", gross.replace(b'"sum"', br'"s\u0075m"', 1)),
        ("Literal tab inside formula", spaces.replace(b" for ", b"\tfor ", 1)),
        ("Extra route field", route[:-1] + b',["Dock East"]]'),
    )
