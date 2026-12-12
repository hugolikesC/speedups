"""Read records from JSON Lines and apply a declarative bulk scoring plan."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __package__:
    from .cohorts import Ballot, Bulk
else:
    from cohorts import Ballot, Bulk


def _object(x, *, keys=None, required=()):
    if not isinstance(x, dict) or any(not isinstance(k, str) for k in x):
        raise TypeError("expected a JSON object with string keys")
    if keys is not None and not x.keys() <= set(keys):
        raise ValueError(f"unknown keys {sorted(x.keys() - set(keys))}")
    if not set(required) <= x.keys():
        raise ValueError(f"missing keys {sorted(set(required) - x.keys())}")
    return x


def _pairs(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate JSON key {k!r}")
        out[k] = v
    return out


def _bad_constant(token):
    raise ValueError(f"invalid JSON constant {token!r}")


def _load(text):
    return json.loads(text, object_pairs_hook=_pairs, parse_constant=_bad_constant)


def evaluate(rows, plan):
    """Return plain JSON-compatible tallies keyed by cohort and then rule."""
    _object(plan, keys=("fields", "metrics", "numbers", "weight", "cohorts", "rules"),
            required=("cohorts", "rules"))
    for name in ("fields", "metrics", "numbers"):
        if name in plan and not isinstance(plan[name], list):
            raise TypeError(f"{name} must be an array of column names")
    index = Bulk.from_rows(rows, **{k: v for k, v in plan.items()
                                  if k in ("fields", "metrics", "numbers", "weight")})
    groups = {}
    for name, spec in _object(plan["cohorts"]).items():
        _object(spec, keys=("where", "exclude", "ranges"))
        for value in spec.values():
            _object(value)
        for limits in spec.get("ranges", {}).values():
            if not isinstance(limits, list) or len(limits) != 2:
                raise ValueError("a numeric range needs two bounds")
        groups[name] = index.select(**spec)

    ballots = {}

    def expression(node):
        if isinstance(node, str):
            return index.metric(node)
        _object(node)
        if node.keys() == {"not"}:
            return ~expression(node["not"])
        _object(node, keys=("at_least", "of"), required=("at_least", "of"))
        if not isinstance(node["of"], list):
            raise TypeError("of must be an array of expressions")
        votes = tuple(expression(x) for x in node["of"])
        if votes not in ballots:
            ballots[votes] = Ballot(votes)
        return ballots[votes].at_least(node["at_least"])

    rules = {name: expression(expr) for name, expr in _object(plan["rules"]).items()}
    reports = index.summarize_many(rules, groups)
    return {c: {r: score.as_dict() for r, score in data.items()}
            for c, data in reports.items()}


def read_lines(stream):
    for i, line in enumerate(stream, 1):
        if not line.strip():
            continue
        try:
            yield _object(_load(line))
        except (TypeError, ValueError) as error:
            raise ValueError(f"invalid record on line {i} ({error})") from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", help="UTF-8 JSON Lines input or - for standard input")
    parser.add_argument("plan", type=Path, help="JSON scoring plan")
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args()
    try:
        plan = _load(args.plan.read_text(encoding="utf-8"))
        if args.records == "-":
            result = evaluate(read_lines(sys.stdin), plan)
        else:
            with open(args.records, encoding="utf-8") as source:
                result = evaluate(read_lines(source), plan)
        print(json.dumps(result, indent=2 if args.pretty else None))
    except (OSError, TypeError, ValueError, KeyError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
