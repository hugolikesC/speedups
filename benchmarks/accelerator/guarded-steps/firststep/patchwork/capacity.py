"""Repeat the 32 disruption checks with a research-only 96-region module."""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import disturbances as d


def run(folder):
    d.m.verify_sources()
    sys.path.insert(0,str(folder))
    import firststep
    assert Path(firststep.__file__).resolve().parent==folder
    expected={}
    for line in (HERE/"DISTURBANCES.md").read_text().splitlines():
        if line.startswith("| ") and line[2].isdigit():
            values=list(map(int,line.strip("| ").replace(",","").split("|")))
            expected[values[0]]=values[1:3]
    assert tuple(expected)==d.COUNTS
    rows=[]
    for count in d.COUNTS:
        rows.append([count,*expected[count]])
    for t in (1,2):
        stream=d.m.inputs(t)["p3"]
        seed=next(seed for k,n,seed,_ in d.m.plan(t) if (k,n)==("n3","p3"))
        for row in rows:
            count=row[0]
            data=bytearray(stream)
            for j in range(count):
                data[(2*j+1)*len(data)//(2*count)]^=128
            buf=bytes(data)
            answer=d.m.reference("n3","p3",seed,buf)
            result,route,work=firststep.report(d.m.source("n3").read_bytes(),"solve",buf,seed)
            assert type(answer)==type(result) and answer==result
            assert all(type(v)==int and v>=0 for v in work) and sum(work[:4])==len(buf)
            assert route in (3,62,63)
            assert (route==63 and 2<=work[4]<=96) or (route==62 and work[4]==1) or (route==3 and work[2]==0)
            row.append(work[2])
    assert any(row[3]>row[1] for row in rows)
    return "".join("| "+" | ".join(f"{x:,}" for x in row)+" |\n" for row in rows)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    output=run(Path(sys.argv[1]).resolve())
    print(output,end="")
    if len(sys.argv)>2:
        assert sys.argv[2:]==["verify"]
        assert output in (HERE/"CAPACITY.md").read_text()
