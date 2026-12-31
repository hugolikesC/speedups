"""Cross-check parsed comprehensions against handwritten loops and exact formulas."""
import argparse
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]))
from speedups.accelerator import Accelerator
from speedups.sum_query import sum_query, _parse

NAMES = ["D","G","R","V","AA","AE","AM","AN","AS","AY","BD","BH","BJ","BO","BP","BQ","BT","BU","BW","BY","CI","CJ","CO","CR"]
FILES = {"applications":"workload","specialists":"specialist","new":"workload","challenges":"stress",
         "corpus":"workload","tiny":"tiny","parsers":"reader","scalar":"candidate"}


def load(kind,name):
    if name not in NAMES:
        raise ValueError(name)
    p=HERE/kind/name/(FILES[kind]+".py")
    spec=spec_from_file_location(kind+"_"+name,p)
    m=module_from_spec(spec)
    sys.modules[spec.name]=m
    spec.loader.exec_module(m)
    return m


def available(kind,name):
    return (HERE/kind/name/(FILES[kind]+".py")).is_file()


def check_app(code,folder,app,expert):
    verified=Accelerator(verify=True)
    direct=Accelerator(strategy="direct")
    for i,size in enumerate((1,3,5,17,128,8192)):
        seed=921733+29*i+NAMES.index(code)
        data=app.generate(seed,size)
        names,edges,expr=_parse(app.SOURCE)
        assert set(names)==data.keys()
        result=sum_query(app.SOURCE,data)
        assert type(result) is int and sum_query(app.SOURCE,data,check=False)==result
        if size<=5:
            assert app.direct(data)==result
        assert direct.sum_query(app.SOURCE,data)==result
        if size==17:
            assert verified.sum_query(app.SOURCE,data)==result
        if expert is not None:
            assert expert.solve(data)==result
        assert app.generate(seed,size)==data
    print(folder,code,"verified",flush=True)


def small():
    for name in NAMES:
        if available("challenges",name):
            seen=set()
            for label,source,data,expected in load("challenges",name).cases():
                assert type(label) is str and label not in seen and type(expected) is int
                seen.add(label)
                yield name+"/"+label,source,data,expected
            assert len(seen)==8,name


def main(folder,partial):
    n=0
    for label,source,data,truth in small():
        try:
            assert Accelerator(verify=True).sum_query(source,data)==truth
        except Exception as e:
            raise RuntimeError(label) from e
        n+=1
    if not partial:
        assert n==192
    print(n,"small checks",flush=True)
    for k in NAMES:
        if partial and not available(folder,k):
            continue
        app=load(folder,k)
        expert=None
        if folder=="applications" and (not partial or available("specialists",k)):
            expert=load("specialists",k)
        try:
            check_app(k,folder,app,expert)
        except Exception as exc:
            raise RuntimeError((folder,k)) from exc


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--partial",action="store_true")
    p.add_argument("--folder",choices=("applications","new"),default="applications")
    args=p.parse_args()
    main(args.folder,args.partial)
