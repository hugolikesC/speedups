"""Specification, independent grouped oracle and loaders for finite tree joins."""
from collections import defaultdict
from importlib.util import spec_from_file_location, module_from_spec
from itertools import product
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
PYTHON = ["D","G","R","V","AA","AE","AM","AN","AS","AY","BD","BH"]
SQL = ["BJ","BO","BP","BQ"]
RUST = ["BT","BU","BW","BY","CI","CJ","CO","CR"]
APPS = ["BT","BU","BW","BY","CI","CJ","CO","CR","D","G","R","V","AA","AE","AM","AN","AS","AY","BD","BH","BJ","BO","BP","BQ"]
ALL = ["D","G","R","V","AA","AE","AM","AN","AS","AY","BD","BH","BJ","BO","BP","BQ","BT","BU","BW","BY","CI","CJ","CO","CR"]


def load(folder, code):
    filename = {"applications":"workload", "new":"workload", "python":"candidate",
                "sql":"candidate", "challenges":"stress"}[folder]
    if code not in ALL:
        raise ValueError(code)
    spec = spec_from_file_location(f"{folder}_{code}", ROOT/folder/code/(filename+".py"))
    mod = module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def validate(tables, edges, group):
    assert type(group) is int and 1 <= group <= 3
    assert type(tables) is tuple and 1 <= len(tables) <= 12
    assert type(edges) is tuple and len(edges)+1 == len(tables)
    for child, e in enumerate(edges,1):
        assert type(e) is tuple and len(e)==3 and all(type(v) is int for v in e)
        p, a, b = e
        assert 0 <= p < child and 1 <= a <= 3 and 1 <= b <= 3
    for table in tables:
        assert type(table) is tuple and len(table)<=32768
        for row in table:
            assert type(row) is tuple and len(row)==4
            assert all(type(v) is int and -2**31 <= v < 2**31 for v in row)


def answer_types(answer):
    assert type(answer) is tuple
    prev = -2**31-1
    for row in answer:
        assert type(row) is tuple and len(row)==3 and all(type(v) is int for v in row)
        assert prev < row[0] <= 2**31-1 and row[1]>0
        prev = row[0]


def brute(tables, edges, group):
    """Expand row choices, using only for small cross products."""
    groups = defaultdict(lambda: [0, 0])
    for take in product(*tables):
        if all(take[p][a] == take[c][b] for c,(p,a,b) in enumerate(edges,1)):
            weight = 1
            for selected in take:
                weight *= selected[0]
            ans=groups[take[0][group]]
            ans[0] += 1
            ans[1] += weight
    return tuple((k,*g) for k,g in sorted(groups.items()))


def oracle(tables, edges, group):
    """Contract each leaf upward, tracking an absolute arithmetic bound as well."""
    children = [[] for _ in tables]
    for c,(p,a,b) in enumerate(edges,1):
        children[p].append((c,a))
    peak = 0

    def visit(node):
        nonlocal peak
        index = group if node == 0 else edges[node-1][2]
        incoming = [(a,visit(c)) for c,a in children[node]]
        result = {}
        for row in tables[node]:
            count, total, bound = 1, row[0], abs(row[0])
            peak = max(peak,count,bound)
            for key, message in incoming:
                hit = message.get(row[key])
                if hit is None:
                    break
                count *= hit[0]
                total *= hit[1]
                bound *= hit[2]
                peak = max(peak,count,bound)
            else:
                k = row[index]
                n,v,u = result.get(k,(0,0,0))
                result[k] = (n+count,v+total,u+bound)
                peak = max(peak,n+count,u+bound)
        return result

    answer = tuple((k,c,v) for k,(c,v,_) in sorted(visit(0).items()))
    return answer, peak


def integer_bound(tables):
    """Product bound independent of plan and order, including partial products."""
    bound = 1
    for table in tables:
        bound *= max(1, sum(max(1,abs(row[0])) for row in table))
    return bound


def sql_answer(query, tables, edges, group):
    import sqlite3
    db = sqlite3.connect(":memory:")
    try:
        for i, rows in enumerate(tables):
            db.execute(f"CREATE TABLE t{i}(w INTEGER,k1 INTEGER,k2 INTEGER,k3 INTEGER)")
            db.executemany(f"INSERT INTO t{i} VALUES (?,?,?,?)",rows)
        db.commit()
        return tuple(db.execute(query(edges,group)))
    finally:
        db.close()
