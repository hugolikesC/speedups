"""Build hand-drawn stress cases using the independent Python verifier."""
from argparse import ArgumentParser
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import cases


def jobs(partial=False):
    for j,k in enumerate(cases.ALL):
        target=HERE/"challenges"/k/"stress.py"
        if partial and not target.exists():
            continue
        spec=spec_from_file_location("arithmetic_"+k,target)
        m=module_from_spec(spec)
        spec.loader.exec_module(m)
        records=list(m.cases())
        assert len(records)==8 and len(set(row[0] for row in records))==8
        for i,(label,src,tables,expected) in enumerate(records):
            result=cases.check.Accelerator(verify=True).sum_query(src,tables)
            assert type(expected) is int and result==expected,(k,label)
            yield dict(id=j*8+i,source=src,tables=tables,answer=str(expected),order=list(cases.ALL))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("dest",type=Path)
    p.add_argument("--partial",action="store_true")
    opts=p.parse_args()
    count=0
    with opts.dest.open("xb") as stream:
        for record in jobs(opts.partial):
            stream.write(cases.packed(record)+b"\n")
            count+=1
    print(count,"stress cases")
