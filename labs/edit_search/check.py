#!/usr/bin/env python3
"""Differential testing against a plain, full dynamic-programming matrix row."""
import argparse
from itertools import product
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from edit_search import Catalog, Engine, Match, build

if not __debug__:
    raise RuntimeError("use Python with assertions enabled")


def reference(a,b):
    row = list(range(len(b)+1))
    for i,x in enumerate(a,1):
        new = [i]
        for j,y in enumerate(b,1):
            new.append(min(new[-1]+1,row[j]+1,row[j-1]+(x!=y)))
        row = new
    return row[-1]


def distances(items,query):
    return tuple(sorted(Match(reference(query,w),i,w) for i,w in enumerate(items)))


def compare(got, expected):
    assert got.matches == expected,(got,expected)
    s = got.stats
    assert s.candidates == s.scored+s.rejected
    assert s.bit_parallel+s.banded <= s.scored
    assert s.index_scored <= s.index_candidates <= s.candidates
    if not s.fallback:
        assert s.candidates <= s.length_eligible
    else:
        assert s.used_index and s.candidates-s.index_candidates <= s.length_eligible


def evaluate(cat,query,answers,radii,methods=("auto",)):
    closest = tuple(h for h in answers if h.distance==answers[0].distance)
    for method in methods:
        compare(cat.nearest(query,method=method),closest)
        for k in radii:
            near = tuple(h for h in answers if h.distance<=k)
            compare(cat.within(query,k,method=method),near)
            compare(cat.nearest(query,k,method=method),tuple(h for h in closest if h.distance<=k))


def binary(engine,quick):
    def words(n):
        return ["".join(chars) for i in range(n+1) for chars in product("ab",repeat=i)]
    data = words(4 if quick else 6)+["","a","abba","ab"]
    queries = words(4 if quick else 6)+["c","ccccccc","abababa","baaaabbb"]
    oracle = [(q,distances(data,q)) for q in queries]
    for k in (None,0,1,2,3,4,8):
        with Catalog(data,indexed_radius=k,engine=engine) as cat:
            for q,all_hits in oracle:
                evaluate(cat,q,all_hits,range(0,6))
    print("PASS",len(data)*len(queries),"binary word pairs across seven index configurations")


def unicode_cases(engine):
    data = ["","A","a","é","e\u0301","é","ß","ss","👩\u200d💻","👩","東京","東亰",
            "abc","acb","abc","a\x00b","\x00","\ud800","\ud800\udc00","𐀀","אבג",
            "Τίνα","色·青","\U0010ffff","cat","cut","cot","cot","✨"*12,"x"*12]
    with Catalog(data,engine=engine) as cat:
        for q in data+["zzz","cit","\u0301","café","a\x00","☃"*11]:
            evaluate(cat,q,distances(data,q),(0,1,2,3,12),("auto","scan","plain"))
        assert cat.nearest("☃"*11).stats.fallback
        assert [h.index for h in cat.within("é",0).matches] == [3,5]
        assert cat.nearest("cit").matches == tuple(Match(1,i,data[i]) for i in (24,25,26,27))
        assert not cat.within("unrelated",1).matches
        assert not cat.within("abc",3).stats.used_index
        assert not cat.within("é",0,method="scan").stats.used_index
        assert cat.index_bytes>0
    print("PASS duplicate ties, empty strings, NUL, Unicode, exact fallback and capped search")


def edited(s,at,kind):
    if kind == 0:
        return s[:at]+"☃"+s[at:]
    if kind == 1:
        return s[:at]+s[at+1:]
    return s[:at]+"☃"+s[at+1:]


def edges(engine):
    # Assign edits right on segment joins, including insertions at either end.
    for k in (1,2,3,5,8):
        word = "AhLz0289byPqrkTU01wXYvÅeßЖ北京💫🧑"
        cuts = {len(word)*i//(k+1) for i in range(k+2)}
        candidates = [edited(word,p,t) for p in cuts for t in range(3)]
        for start in sorted(cuts):
            x = word
            for j in range(k):
                x = edited(x,(start+2*j)%(len(x)+1),j%3)
            candidates.append(x)
        with Catalog(candidates,indexed_radius=k,engine=engine) as cat:
            evaluate(cat,word,distances(candidates,word),range(k+1))
        with Catalog([word],indexed_radius=k,engine=engine) as cat:
            for q in candidates:
                evaluate(cat,q,distances([word],q),range(k+1))
    print("PASS segment-edge edits, both alignment directions and radii through eight")


def randomized(engine,quick):
    rng = Random(3598)
    alphabet = "abaCdé☐🤍\x00"
    sizes = [0,1,3,8,23,62,63,64,65,66,95,129,257]
    reps = 1 if quick else 3
    for length in sizes:
        for _ in range(reps):
            def word(n):
                return "".join(rng.choices(alphabet,k=n))
            q = word(length)
            data = [word(length),word(max(0,length-2)),word(length+3)]
            for edits in range(1,10):
                x = q
                for _ in range(edits):
                    x = edited(x,rng.randrange(len(x)+1),rng.randrange(3))
                data.append(x)
            data += [q+"a","b"+q,("Ω"+q[1:]) if q else ""]
            all_hits = distances(data,q)
            for k in (1,2,5):
                with Catalog(data,indexed_radius=k,engine=engine) as cat:
                    evaluate(cat,q,all_hits,(0,1,2,5,10,512),("auto","scan","plain"))
                    counters = cat.within(q,512,method="plain").stats
                    if length == 64:
                        assert counters.bit_parallel and not counters.banded
                    if length == 65:
                        assert counters.banded and not counters.bit_parallel
    print("PASS independent full DP checks across the 63, 64 and 65 code-point transition")


def reject(kind,fn):
    try:
        fn()
    except kind:
        return
    raise AssertionError(f"expected {kind}")


def lifecycle(engine):
    with Catalog([],engine=engine) as cat:
        evaluate(cat,"empty",(),(0,1,2,4))
    reject(RuntimeError,lambda:cat.nearest("x"))
    cat.close()
    reject(ValueError,lambda:Catalog([],indexed_radius=9,engine=engine))
    reject(TypeError,lambda:Catalog("word",engine=engine))
    reject(TypeError,lambda:Catalog([b"x"],engine=engine))
    with Catalog(("term" for _ in range(3)),engine=engine,indexed_radius=None) as cat:
        assert len(cat)==3 and not cat.index_bytes
        assert len(cat.nearest("term").matches)==3
        reject(TypeError,lambda:cat.nearest(1))
        reject(ValueError,lambda:cat.within("q",-1))
        reject(ValueError,lambda:cat.nearest("x",method="other"))
    print("PASS empty input, invalid parameters, closed handles and generator input")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick",action="store_true")
    parser.add_argument("--library",type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="edit-check-") as tmp:
        engine = Engine(args.library or build(tmp))
        lifecycle(engine)
        unicode_cases(engine)
        edges(engine)
        binary(engine,args.quick)
        randomized(engine,args.quick)
    print("PASS all checks")


if __name__ == "__main__":
    main()
