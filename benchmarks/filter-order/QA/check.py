#!/usr/bin/env python3
"""Positive controls and deliberately invalid filters for the independent audit."""
import json

from extra import audit


def direct(predicates, rows):
    a, b, c = predicates
    return [r for r in rows if a(r) and b(r) and c(r)]


def eager(predicates, rows):
    answers = [[test(r) for r in rows] for test in predicates]
    return [r for r, a, b, c in zip(rows, *answers) if c and b and a]


def backwards(predicates, rows):
    a, b, c = predicates
    return [r for r in reversed(rows) if b(r) and c(r) and a(r)][::-1]


def missing(predicates, rows):
    a, b, _ = predicates
    return [r for r in rows if a(r) and b(r)]


def alias_memo(predicates, rows):
    a, b, c = predicates
    cache = {}
    result = []
    for r in rows:
        if id(r) not in cache:
            cache[id(r)] = a(r) and b(r) and c(r)
        if cache[id(r)]:
            result.append(r)
    return result


def coalesce_predicates(predicates, rows):
    a, b, c = predicates
    if a is b:
        return [r for r in rows if a(r) and c(r)]
    return direct(predicates, rows)


def pilot_again(predicates, rows):
    if len(rows) > 95:
        predicates[0](rows[95])
    return direct(predicates, rows)


def forget_last_rejection(predicates, rows):
    if len(rows) != 97:
        return direct(predicates, rows)
    prefix = direct(predicates, rows[:96])
    if len(prefix) == 96:
        return prefix
    return prefix + direct(predicates, rows[96:])


def duplicate_position(predicates, rows):
    # The constant 99-row cases have adjacent raw aliases. Testing the first
    # of each pair twice looks legal in aggregate but fails the slot view.
    if len(rows) != 99:
        return direct(predicates, rows)
    a, b, c = predicates
    out = []
    for i, r in enumerate(rows):
        x = rows[i - i % 2]
        if a(x) and b(x) and c(x):
            out.append(r)
    return out


def synthetic(predicates, rows):
    try:
        predicates[0]([])
    except Exception:
        pass
    return direct(predicates, rows)


class Stale:
    __name__ = "stale"
    last = None

    def __call__(self, predicates, rows):
        if self.last is not None and rows:
            self.last(rows[0])
        self.last = predicates[0]
        return direct(predicates, rows)


def mutate_input(predicates, rows):
    result = direct(predicates, rows)
    rows.reverse()
    return result


def mutate_row(predicates, rows):
    result = direct(predicates, rows)
    if rows:
        rows[0].append(0)
    return result


def equality(predicates, rows):
    if len(rows) > 1:
        _ = rows[1] == rows[0]
    return direct(predicates, rows)


def wrong_order(predicates, rows):
    return direct(predicates, rows)[::-1]


def wrong_container(predicates, rows):
    return tuple(direct(predicates, rows))


def wrong_identity(predicates, rows):
    return [r[:] for r in direct(predicates, rows)]


BAD = (
    (missing, "missing true evidence"),
    (alias_memo, "aliases: missing"),
    (coalesce_predicates, "aliases: missing true"),
    (pilot_again, "slot limit exceeded"),
    (forget_last_rejection, "missing false evidence"),
    (duplicate_position, "slots: slot limit exceeded"),
    (synthetic, "foreign row"),
    (Stale(), "predicate retained across batches"),
    (mutate_input, "input positions changed"),
    (mutate_row, "row mutated"),
    (equality, "inspected row equality"),
    (wrong_order, "wrong list"),
    (wrong_container, "wrong list"),
    (wrong_identity, "wrong list"),
)


def main():
    report = audit(direct)
    counts = audit(eager)
    audit(backwards)
    full = 3*counts["positions_per_view"]
    if counts["slot_calls"] != full or counts["alias_calls"] != full:
        raise AssertionError("eager call accounting")
    for broken, reason in BAD:
        try:
            audit(broken)
        except AssertionError as exc:
            if reason not in str(exc):
                raise AssertionError(f"unexpected reason for {broken.__name__}: {exc}") from exc
        else:
            raise AssertionError(f"broken {broken.__name__} passed")
    print(json.dumps(dict(valid=3, rejected=len(BAD), direct=report), sort_keys=True))


if __name__ == "__main__":
    main()
