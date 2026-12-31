"""Check input identities, schedules and whole commands on document tables."""
from argparse import ArgumentParser
import json
from math import prod
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit
import transfer
import confirm
import check


def read(turn, tables=None):
    original, _ = audit.read(turn)
    raw = (audit.M / f"document-{turn}.jsonl").read_bytes().splitlines()
    assert len(raw) == 25
    meta = json.loads(raw[0])
    for k in ("python","modules","turn","revision","arch","system","version"):
        assert meta[k] == original[k]
    assert meta["snapshot"] == transfer.SOURCE and meta["sizes"] == transfer.ROWS
    rows = {}
    for i, line in zip(transfer.order(turn),raw[1:]):
        r = json.loads(line)
        j = r["job"]
        assert j["id"] == i and j["folder"] == "corpus" and j["name"] == check.NAMES[i]
        mod = check.load("corpus",j["name"])
        names,edges,_ = check._parse(mod.SOURCE)
        assert len(names) == 2 and list(names) == j["tables"]
        assert j["formula"] == confirm.digest(mod.SOURCE.encode("ascii"))
        assert j["relation"] == edges[0][2]
        assert all(audit.stamp(j[k]) for k in ("formula","source","answer"))
        assert j["rows"] == [transfer.ROWS[n.removesuffix("2")] for n in names]
        assert j["choices"] == prod(j["rows"]) and j["length"] > 0
        audit.verify_row(r, confirm.sequence(200+i,"corpus",turn))
        if tables is not None:
            assert transfer.case(i,tables)[0] == j
        rows[i] = r
    assert len(rows) == 24 and sum(len(r["ns"]) for r in rows.values()) == 480
    return [rows[i] for i in range(24)]


def success(data, rival):
    return all(audit.stats(rows,rival)[0] >= 2 and
               all(r["t"]["A"]*10 <= r["t"][rival]*11 for r in rows) for rows in data)


def render(inputs):
    data = read(1,transfer.prepare() if inputs else None), read(2)
    assert transfer.order(1) == transfer.order(2)[::-1]
    for a,b in zip(*data):
        assert a["job"] == b["job"] and a["sequence"] == b["sequence"][::-1]
    out = ["# The price of one question on a documentation tree", "",
           "[Transfer design](DOCUMENTS.md) · [First pass](measurements/document-1.jsonl) · "
           "[Second pass](measurements/document-2.jsonl) · [Audit](audit_documents.py)", "",
           "We measured 24 new questions over the metadata of 3,439 Markdown documents. "
           "Every one of the 960 commands returned exactly the expected bytes. "
           "Each invocation began with a fresh process and a prepared JSON file, "
           "created its own working data, printed one integer and exited. The document "
           "export, installation and final answer checks are outside the timer. The "
           "operating system may keep file pages in memory.", "",
           "A uses the checked interface. D is the corresponding Python comprehension, "
           "X a specialist for the given expression and U the same general command "
           "with row validation skipped on known valid data. X has access to the formula "
           "in advance. The two passes used the [same versions and wheels](RESULTS.md) "
           "as the synthetic study, with reversed order and a change of Python version. "
           "These are constructed workloads on one machine.", "",
           "| Pass | Rival | A total ms | Rival total ms | Rival / A | A wins | Ties | Losses | Min | Max |",
           "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for turn,rows in enumerate(data,1):
        for rival in "DXU":
            ratio,w,t,l,lo,hi = audit.stats(rows,rival)
            base,comp = (sum(x["t"][k] for x in rows)/1e6 for k in ("A",rival))
            out.append(f"| {turn} | {rival} | {base:.3f} | {comp:.3f} | {ratio:.3f}× | "
                       f"{w} | {t} | {l} | {lo:.3f}× | {hi:.3f}× |")
    out.extend(["", "Times are sums of the 24 per-job medians. Each median covers five "
                "fresh launches. Ratios above one favor A. The predefined test for each "
                "rival requires twofold savings in aggregate in both passes and at most "
                "a 10% loss on any individual job.", ""])
    for rival in "DXU":
        verb = "passed" if success(data,rival) else "missed"
        out.append(f"* A {verb} this target against {rival}.")
    for turn,rows in enumerate(data,1):
        out.extend(["", f"## Pass {turn} in milliseconds", "",
                    "The pair count is before any condition. The same row can appear on "
                    "both sides when the question compares a table with itself.", "",
                    "| Job | Tables | Pairs | A | D | X | U | D/A | X/A |",
                    "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for rec in rows:
            j,t = rec["job"],rec["t"]
            name = j["name"]
            names = " × ".join(j["tables"])
            out.append(f'| [{name}](corpus/{name}/README.md) | {names} | {j["choices"]:,} | '
                       + "".join(f"{t[m]/1e6:.3f} | " for m in "ADXU")
                       + f'{audit.ratio(rec):.3f}× | {audit.ratio(rec,"X"):.3f}× |')
    return "\n".join(out)+"\n"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("verify","report"))
    p.add_argument("--inputs", action="store_true")
    opts = p.parse_args()
    report = render(opts.inputs)
    if opts.mode == "verify":
        assert (HERE/"TRANSFER.md").read_bytes() == report.encode()
        print("Verified 960 fresh commands over document metadata.")
    else:
        print(report,end="")
