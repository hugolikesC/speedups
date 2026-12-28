"""Application-free round trip with scripted durations. No source archive or real timer."""
from copy import deepcopy
from itertools import count
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
import locality as study
from locality import c, e, p, need
import report

APP = b"""
def inputs(seed):
    return {"local": ((seed, 0, 0),)*8,
            "turnover": tuple((seed, i, i) for i in range(8))}
def direct(data):
    return tuple(i for seed, i, j in data)
def integrated(factory, data):
    return direct(data)
"""
FEATURE = b"def group(job): return bool(job[-1][1])"


class Fake:
    """Two distinct timing profiles with a useful alternative only on local jobs."""
    def tune(self, direct, options, examples, **rules):
        def scripted():
            yield 0
            now = 1
            for i in range(2):
                for t in range(4):
                    first = (i+t) % 2
                    for j in (first, 1-first):
                        yield now
                        now += (100, (40, 140)[i])[j]
                        yield now
            yield now + 1
        return Model(direct, options, examples, clock=scripted().__next__, verify=False, **rules)


class Model:
    def __init__(self, direct, options, examples, *, group, clock, verify, **rules):
        start = clock()
        self.group = group or (lambda x: None)
        self.methods = dict(reference=direct, **options)
        self.timings = []
        groups = {}
        for i, data in enumerate(examples):
            label = self.group(data)
            samples = [[], []]
            for t in range(4):
                first = (i+t) % 2
                for j in (first, 1-first):
                    before = clock()
                    result = self.methods[c.METHODS[j]](data)
                    samples[j].append(clock()-before)
                    need(result == direct(data), "mock reply")
            groups.setdefault(label, []).append(samples)
            for name, ns in zip(c.METHODS, samples):
                self.timings.append((i, label, name, ns))
        self.decisions = [(k, c.decide(v)) for k, v in groups.items()]
        self.elapsed_ns = clock()-start

    def name_for(self, data):
        return dict(self.decisions).get(self.group(data), "reference")

    def apply(self, data):
        return self.methods[self.name_for(data)](data)


def main():
    recipes = dict.fromkeys(p.CODES, APP)
    features = dict.fromkeys(p.CODES, FEATURE)
    features["B"] = f"def group(job): return job[0][0] == {study.HELD}".encode()
    features["C"] = b"def group(job): return 1"
    features["D"] = b"def group(job): return bool(job[0][1]) if job[0][0] == %d else 1" % study.TRAIN
    pin = study.manifest(features)
    rows = {}
    for code in p.CODES:
        rows[code] = study.attempt(code, recipes[code], features[code], Fake, Model,
                                   clock=count(1, 10000).__next__)
    data = dict(freeze=p.stamp(pin), rows=rows, runtime=dict(
        python="3.13.1", os="Linux", machine="demo", hash_seed=e.HASH_SEED))
    study.verify(data, pin)
    need(rows["C"]["failure"][0] == "train" and rows["D"]["failure"][0] == "local/feature",
         "missing diagnostic")
    need(sum(bool(r["failure"]) for r in rows.values()) == 2, "unexpected failures")
    job = rows["A"]["jobs"][0]
    need(report.same_partition(rows["A"]) and not report.same_partition(rows["B"]),
         "Boolean complement or changed partition")
    need(job["choices"] == dict(Tuned="reference", Shape="integrated", Custom="integrated")
         and rows["B"]["jobs"][0]["choices"]["Custom"] == "reference", "route or fallback")
    orders = job["order"][1:]
    need(all(set(column) == set(study.ARMS) for column in zip(*orders)) and
         len({pair for line in orders for pair in zip(line, line[1:])}) == 12, "balance")
    with TemporaryDirectory() as temp:
        path = Path(temp)/"synthetic.json"
        p.save(path, data)
        study.replay(p.read(path), recipes, features, Fake, Model)
    other = deepcopy(data)
    other["runtime"]["python"] = "3.15.1"
    other["rows"]["E"]["jobs"][0]["info"]["output"] = "a"*64
    body = "\n".join(report.report([data, other], pin))
    need("96 of 99" in body and "different inputs" in body, "unmatched denominator")
    need(report.times(rows["A"])["first"]["Custom"] == 100000, "calibration accounting")
    for mutate in (lambda r: r["fits"]["Shape"]["log"][0][3].clear(),
                   lambda r: r["jobs"][0]["choices"].update(Custom="reference"),
                   lambda r: r["jobs"][1]["info"].update(custom=0),
                   lambda r: r["jobs"][0]["order"].reverse(),
                   lambda r: r["jobs"][0]["ns"][0].clear()):
        row = deepcopy(rows["A"])
        mutate(row)
        try:
            study.verify_row("A", row)
        except p.Problem:
            continue
        raise AssertionError("accepted corrupt record")
    print("Synthetic schedules, decisions, setup, failure records, coverage and replay passed.")


if __name__ == "__main__":
    main()
