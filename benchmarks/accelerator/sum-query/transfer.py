"""Transfer to a fixed Git snapshot. Time one whole command per invocation."""
from argparse import ArgumentParser
import json
from math import prod
from pathlib import Path
from random import Random
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import confirm
import documents
import check

SOURCE = "d29225ad86235f56f2bc1db361702325cbd80742"
ROWS = dict(pages=3439, counts=3439, links=3952, layout=3439, sections=3439,
            folders=2756, traffic=3439, lengths=3952)


def order(turn):
    ids = list(range(24))
    Random(293017).shuffle(ids)
    return ids if turn == 1 else ids[::-1]


def case(i, tables):
    name = check.NAMES[i]
    app = check.load("corpus", name)
    names, edges, _ = check._parse(app.SOURCE)
    assert len(names) == 2
    data = {n:tables[n.removesuffix("2")] for n in names}
    expected = check.Accelerator(verify=True).sum_query(app.SOURCE, data)
    expert = app.specialist(data)
    assert type(expert) is int and expert == expected, name
    raw = json.dumps(data, sort_keys=True, separators=(",", ":")).encode("ascii")
    answer = (str(expected)+"\n").encode("ascii")
    signature = confirm.digest
    rows = [len(data[n]) for n in names]
    job = dict(id=i, folder="corpus", name=name, rows=rows, tables=list(names),
               choices=prod(rows), relation=edges[0][2], length=len(raw),
               source=signature(raw), formula=signature(app.SOURCE.encode("ascii")),
               answer=signature(answer))
    return job, raw, answer


def prepare():
    tables = documents.records()
    assert {k:len(t) for k,t in tables.items()} == ROWS
    return tables


def measure(opts):
    tables = prepare()
    exe = opts.python.absolute()
    turn = opts.turn
    meta = confirm.runtime(exe)
    meta.update(turn=turn, snapshot=SOURCE, sizes=ROWS, revision=confirm.REVISION)
    with TemporaryDirectory() as cache, opts.dest.open("x",encoding="ascii") as out:
        print(json.dumps(meta,separators=(",",":")), file=out, flush=True)
        path = Path(cache)/"data.json"
        for n,i in enumerate(order(turn), 1):
            job, raw, answer = case(i, tables)
            path.write_bytes(raw)
            seq = confirm.sequence(200+i, "corpus", turn)
            times = confirm.trial(exe, path, "corpus", job["name"], seq, answer)
            record = dict(job=job, sequence=seq, ns=times)
            print(json.dumps(record,separators=(",",":")), file=out, flush=True)
            print(n, job["name"], job["choices"], flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("turn", type=int, choices=(1,2))
    p.add_argument("python", type=Path)
    p.add_argument("dest", type=Path)
    measure(p.parse_args())
