"""Score named columns in a UTF-8 CSV file, with exact JSON output.

Examples are in README.md. A dash in place of a filename reads standard input.
"""
import argparse
from contextlib import contextmanager
import csv
from dataclasses import asdict
from decimal import Decimal
from fractions import Fraction
from io import TextIOWrapper
from itertools import islice
import json
import sys

from bitplanes import PackedScores, agreement_counts
from incremental import IncrementalScores
from ranks import RankTable
from textscore import TextScorer


@contextmanager
def _source(path):
    if path != "-":
        with open(path, encoding="utf-8-sig", newline="") as stream:
            yield stream
    elif hasattr(sys.stdin, "buffer"):
        # Avoid locale, replacement decoding and newline differences on pipes.
        stream = TextIOWrapper(sys.stdin.buffer, encoding="utf-8-sig", newline="")
        try:
            yield stream
        finally:
            stream.detach()
    else:
        yield sys.stdin


def _fraction(value):
    if not isinstance(value, Fraction):
        raise TypeError(f"cannot serialize {type(value).__name__}")
    # Decimal(int) is exact and can print fractions with very large common
    # denominators without modifying the interpreter's int-to-string limit.
    n = format(Decimal(value.numerator), "f")
    return n if value.denominator == 1 else n + "/" + format(Decimal(value.denominator), "f")


def _rows(path, requested):
    with _source(path) as source:
        reader = csv.reader(source, strict=True)
        header = next(reader, None)
        if not header or "" in header or len(set(header)) != len(header):
            raise ValueError("expected a nonempty header with distinct column names")
        missing = set(requested).difference(header)
        if missing:
            raise ValueError(f"missing columns {sorted(missing)}")
        fields = [header.index(k) for k in requested]
        for row in reader:
            if len(row) != len(header):
                raise ValueError(f"wrong number of fields ending at line {reader.line_num}")
            yield tuple(row[i] for i in fields)


def _batches(rows, size):
    if size < 1:
        raise ValueError("batch size must be positive")
    while batch := list(islice(rows, size)):
        yield batch


def _flag(text):
    if text not in ("0", "1"):
        raise ValueError("flag columns must contain only 0 or 1")
    return text == "1"


def _packed(opt):
    names, groups = opt.columns, opt.group
    if len(set(names)) != len(names) or len(set(groups)) != len(groups):
        raise ValueError("duplicate comparison column or group")
    result = {"rows": 0, "counts": {key: [0, 0] for key in names},
              "groups": {g: {key: [0, 0] for key in names} for g in groups}}

    def add(out, counts):
        for name, (hits, total) in counts.items():
            out[name][0] += hits
            out[name][1] += total

    rows = _rows(opt.path, [opt.reference, *names, *groups])
    for batch in _batches(rows, opt.batch):
        columns = iter(zip(*batch))
        ref = next(columns)
        data = {key: next(columns) for key in names}
        labels = set(ref)
        for c in data.values():
            labels.update(c)
        result["rows"] += len(ref)
        if not groups:
            add(result["counts"], agreement_counts(ref, data, choices=labels))
            continue
        index = PackedScores(ref, data, choices=labels)
        add(result["counts"], index.counts())
        for group, flags in zip(groups, columns, strict=True):
            add(result["groups"][group], index.counts(index.mask(bytes(map(_flag, flags)))))
    return result


def _pairs(opt):
    index = IncrementalScores(_rows(opt.path, [opt.left, opt.right]))

    def snapshot():
        accuracy, f1 = index.scores()
        return {"rows": len(index), "accuracy": accuracy, "macro_f1": f1}

    initial = snapshot()
    if not opt.replace:
        return initial
    if opt.replace == opt.path == "-":
        raise ValueError("only one input may use standard input")
    edits = 0
    for row_id, left, right in _rows(opt.replace, ["row_id", opt.left, opt.right]):
        try:
            index.update(int(row_id), left, right)
        except KeyError as exc:
            raise ValueError("replacement row_id is outside the table") from exc
        edits += 1
    return {"before": initial, "replacements": edits, "after": snapshot()}


def _ranks(opt):
    rows = _rows(opt.path, [opt.score, opt.positive])
    table = RankTable(opt.bins, ((int(s), _flag(p)) for s, p in rows),
                      reward=opt.reward, penalty=opt.penalty)
    r = table.report()
    result = dict(asdict(r), auc=r.auc, precision=r.precision, recall=r.recall,
                  coverage=r.coverage)
    if opt.top is not None:
        cut, yes, no = table.top(opt.top)
        result["top"] = {"threshold": cut, "positive": yes, "negative": no}
    if opt.at is not None:
        yes, no = table.at(opt.at)
        result["at"] = {"threshold": opt.at, "positive": yes, "negative": no}
    return result


def _text(opt):
    rows = _rows(opt.path, [opt.value, *opt.references])
    n = 0
    exact = f1 = Fraction(0)
    for batch in _batches(rows, opt.batch):
        index = TextScorer(row[1:] for row in batch)
        a, b = index.mean(row[0] for row in batch)
        n += len(batch)
        exact += len(batch) * a
        f1 += len(batch) * b
    if not n:
        raise ValueError("cannot average zero text rows")
    return {"rows": n, "exact_match": exact / n, "f1": f1 / n}


def arguments(argv):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for name, handler, help_text in (
        ("packed", _packed, "column agreement counts with optional binary groups"),
        ("pairs", _pairs, "exact agreement rate and macro-F1"),
        ("ranks", _ranks, "tied AUROC and best reward threshold"),
        ("text", _text, "normalized exact match and token multiset F1"),
    ):
        command = sub.add_parser(name, help=help_text)
        command.add_argument("path", help="input CSV file or -")
        command.set_defaults(run=handler)
        if name in ("packed", "text"):
            command.add_argument("--batch", type=int, default=16384, help="rows per chunk")
        if name == "packed":
            command.add_argument("reference")
            command.add_argument("columns", nargs="+")
            command.add_argument("--group", action="append", default=[], help="0/1 column, repeatable")
        elif name == "pairs":
            command.add_argument("left")
            command.add_argument("right")
            command.add_argument("--replace", help="CSV containing row_id and both paired columns")
        elif name == "ranks":
            command.add_argument("score")
            command.add_argument("positive")
            command.add_argument("--bins", type=int, required=True)
            command.add_argument("--reward", type=int, default=1)
            command.add_argument("--penalty", type=int, default=1)
            command.add_argument("--top", type=int)
            command.add_argument("--at", type=int)
        elif name == "text":
            command.add_argument("value")
            command.add_argument("references", nargs="+")
    return p.parse_args(argv)


def main(argv=None):
    opt = arguments(argv)
    try:
        result = opt.run(opt)
        print(json.dumps(result, default=_fraction, sort_keys=True))
    except (OSError, ValueError, csv.Error) as exc:
        raise SystemExit(f"score: {exc}") from None


if __name__ == "__main__":
    main()
