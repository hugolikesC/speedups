"""Independent cross-check specific to the drivetrain example. Not a timed method."""
from collections import defaultdict
from itertools import product
from math import prod
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import confirm
import model


def buckets(rows, signature, metrics):
    groups=defaultdict(lambda:[0,0,0])
    for row in rows:
        entry=groups[signature(row)]
        amount,minutes=metrics(row)
        entry[0]+=1
        entry[1]+=amount
        entry[2]+=minutes
    return groups


def quotes(tables):
    """Enumerate distinct combinations of interface attributes.

    Price and minute totals can be added over an interface bucket because
    neither field affects compatibility. Labour rate is held fixed in
    each work-order bucket. Each subtotal is repeated once for every
    independent choice of items in the five other buckets.
    """
    orders,bodies,cassettes,rears,levers,cables=tables
    normal=lambda r:(r[2],r[3])
    work=buckets(orders,lambda r:r[:3],lambda r:(r[3],0))
    body=buckets(bodies,lambda r:r[:2],normal)
    cassette=buckets(cassettes,lambda r:r[:2],normal)
    rear=buckets(rears,lambda r:r[:2],normal)
    lever=buckets(levers,lambda r:r[0],lambda r:(r[2]+r[1],r[3]))
    # A cable's contribution depends on the requested length. Build each
    # summary by checking individual kits, without sorted-prefix indexes.
    lengths={run for hub,run,rate in work}
    kits={}
    for run in lengths:
        usable=[r for r in cables if r[0]>=run]
        kits[run]=(len(usable),sum(r[2]+run*r[1] for r in usable),sum(r[3] for r in usable))
    totals=defaultdict(lambda:[0,0])
    for (hub,run,rate),order in work.items():
        kit=kits[run]
        if not kit[0]:
            continue
        for ((family,spline),b),((teeth,fit),c),((reach,pull),d) in product(
                body.items(),cassette.items(),rear.items()):
            if family!=hub or fit!=spline or reach<teeth or pull not in lever:
                continue
            parts=(order,b,c,d,lever[pull],kit)
            count=prod(n for n,_,_ in parts)
            amount=sum((cost+rate*minutes)*(count//n) for n,cost,minutes in parts)
            totals[hub][0]+=count
            totals[hub][1]+=amount
    return tuple((hub,*totals[hub]) for hub in sorted(totals))


def check():
    import audit
    rounds,_,_=audit.data()
    for i,spec in enumerate(confirm.specs()):
        if spec[:2]!=("new","R"):
            continue
        args=model.load("new","R").generate(spec[3],spec[2])
        out=quotes(args[0])
        assert out==model.oracle(*args)
        if spec[2]==4:
            assert out==model.brute(*args)
        for rs in rounds:
            rec=rs[i]["job"]
            assert rec["source"]==confirm.digest(args)
            assert rec["answer"]==confirm.digest(out)
            assert rec["matches"]==sum(n for k,n,s in out)
        print(spec[2], sum(n for k,n,s in out), out)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    check()
