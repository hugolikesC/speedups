"""Check exact scalar types, insertion order, quote changes and budget totals."""

import json
from records import cases


def require(ok, reason):
    if not ok:
        raise AssertionError(reason)


def typed(record):
    # Ordinary dict equality ignores order and considers True equal to 1.
    return tuple((key, type(value), value) for key, value in record.items())


def wire(record):
    require(type(record) is dict and 1 <= len(record) <= 400, "record")
    for name, value in record.items():
        require(type(name) is str and len(name) <= 4096, "label")
        if type(value) is str:
            require(len(value) <= 4096, "text length")
        elif type(value) is int:
            require(-(2**63) <= value < 2**63, "integer bounds")
        else:
            require(type(value) is bool or value is None, "value type")
    result = json.dumps(record, ensure_ascii=False, allow_nan=False,
                        separators=(",", ":")).encode("utf-8")
    require(typed(json.loads(result)) == typed(record), "ordered UTF-8 round trip")
    return result


def unpack(row):
    header = ("event", "day", "guests", "budget", "forecast", "committed",
              "deposits", "remaining", "over_budget")
    require(tuple(row)[:len(header)] == header, "summary order")
    require(type(row["event"]) is str and type(row["over_budget"]) is bool, "header type")
    require(all(type(row[k]) is int for k in header[1:-1]), "summary integers")
    groups = {}
    for key in tuple(row)[len(header):]:
        name, field = key.split("/")
        groups.setdefault(name, {})[field] = row[key]
    require(len(groups) == 16, "service count")

    budget = forecast = committed = deposits = 0
    order = list(header)
    for name, item in groups.items():
        fields = ["fixed", "per_guest", "cap", "quote", "accepted"]
        require(all(type(item[k]) is int for k in ("fixed", "per_guest", "cap", "forecast")),
                "line amounts")
        require(type(item["accepted"]) is bool, "acceptance type")
        quote = item["quote"]
        if quote is None:
            require(not item["accepted"], "approval without a price")
            cost = item["fixed"] + row["guests"] * item["per_guest"]
        else:
            require(type(quote) is int and quote >= 0, "quoted price")
            cost = quote
            if item["accepted"]:
                fields.append("deposit")
                whole, remainder = divmod(cost, 4)
                require(type(item["deposit"]) is int and item["deposit"] == whole + (remainder >= 2),
                        "deposit rounding")
                committed += cost
                deposits += item["deposit"]
            else:
                fields.extend(("round", "expires", "terms"))
                require(type(item["round"]) is int and item["round"] in (1, 2), "offer round")
                require(type(item["expires"]) is int and item["expires"] >= row["day"], "expiry")
                require(type(item["terms"]) is str and item["terms"], "pending terms")
        require(cost == item["forecast"], "price selection")
        budget += item["cap"]
        forecast += cost
        order.extend(name + "/" + field for field in fields + ["forecast"])
    require(list(row) == order, "field order and optional keys")
    expected = (budget, forecast, committed, deposits, budget - forecast, forecast > budget)
    require(tuple(row[k] for k in header[3:]) == expected, "budget balance")
    return groups


def verify(seed):
    sample = cases(seed)
    require(type(sample) is dict and tuple(sample) == ("event-budget",), "case label")
    rows = sample["event-budget"]
    require(type(rows) is list and len(rows) == 84, "four snapshots on 21 days")
    require(len({id(row) for row in rows}) == len(rows), "separate snapshots")
    fields = sum(map(len, rows))
    require(1500 <= fields <= 40000, "field count")
    outputs = list(map(wire, rows))
    size = sum(map(len, outputs))
    require(size < 4 * 1024**2, "total bytes")

    names = tuple(unpack(rows[0]))
    approved = {}
    expired = {}
    replacements = set()
    for i, row in enumerate(rows):
        day, phase = i // 4 + 1, i % 4
        require(row["day"] == day, "calendar")
        lines = unpack(row)
        pressure = sorted(names, key=lambda n: lines[n]["forecast"] - lines[n]["cap"], reverse=True)
        require(list(lines) == (list(names) if phase < 2 else pressure), "view order")
        if phase == 2:
            other = rows[i - 1]
            require(row.keys() == other.keys() and
                    all(type(row[k]) is type(other[k]) and row[k] == other[k] for k in row),
                    "unchanged values between views")
            require(outputs[i] != outputs[i - 1], "order-only change")
        for name, item in lines.items():
            if name in approved:
                require(typed(item) == approved[name], "accepted price changed")
            if item["accepted"]:
                if name not in approved:
                    before = rows[i - 1]
                    require(phase == 3 and before[name + "/expires"] == day, "decision day")
                    require(before[name + "/quote"] == item["quote"], "approved amount")
                    require(before[name + "/round"] == 2 or item["quote"] <= item["cap"],
                            "first offer over cap")
                approved[name] = typed(item)
            if phase == 0 and i and rows[i - 1].get(name + "/expires") == day - 1:
                require(item["quote"] is None, "missing unquoted day")
                amount = rows[i - 1][name + "/quote"]
                require(amount > item["cap"], "eligible offer lapsed")
                expired[name] = (day, amount)
            if item.get("round") == 2:
                gap, amount = expired[name]
                require(item["quote"] < amount and item["expires"] == gap + 2, "replacement")
                if name not in replacements:
                    require(day == gap + 1 and phase == 1, "replacement day")
                replacements.add(name)
    require(len(approved) == 16 and replacements == set(expired) and replacements, "lifecycle")
    require(rows[-1]["Posters/quote"] == 0, "donated service")
    require(rows[-1]["Main hall/quote"] == rows[-1]["Main hall/cap"], "at-cap decision")
    require({r["over_budget"] for r in rows} == {False, True}, "both budget outcomes")

    again = cases(seed)["event-budget"]
    require(outputs == list(map(wire, again)), "deterministic ordered bytes")
    key_changes = sum(a.keys() != b.keys() for a, b in zip(rows, rows[1:]))
    require(key_changes > 0, "key changes")
    print(seed, len(rows), fields, size, key_changes, len(replacements))


if __name__ == "__main__":
    print("seed frames fields bytes key_changes replacements")
    for sample_seed in (1, 2):
        verify(sample_seed)
