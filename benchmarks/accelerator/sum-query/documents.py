"""Rebuild numeric documentation tables from the pinned public Git snapshot."""
from collections import Counter
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path

HERE=Path(__file__).resolve().parent


def records():
    reader=HERE.parent/"fresh-process"/"corpus"/"pages.py"
    spec=spec_from_file_location("public_pages",reader)
    pages=module_from_spec(spec)
    spec.loader.exec_module(pages)
    docs=pages.documents()
    folder_names=[str(Path(p).parent) for p,_,_ in docs]
    directories={p:i for i,p in enumerate(sorted(set(folder_names)))}
    ids=[directories[p] for p in folder_names]
    incoming=Counter(j for _,_,dst in docs for j in dst)
    out={k:[] for k in ("pages","counts","links","layout","sections","folders","traffic","lengths")}
    totals={j:[0,0,0] for j in directories.values()}
    prefixes=tuple(b"#"*n+b" " for n in range(1,7))
    for i,(name,raw,links) in enumerate(docs):
        lines=raw.splitlines()
        count=sum(1 for s in lines if s.startswith(prefixes))
        directory=ids[i]
        n=len(lines)
        out["pages"].append((i,directory,len(raw),n))
        out["counts"].append((i,count,len(links),incoming[i]))
        out["traffic"].append((directory,i,len(links),incoming[i]))
        out["sections"].append((i,directory,count,n))
        out["layout"].append((i,len(name.encode("utf8")),name.count("/"),max(map(len,lines),default=0)))
        for target in links:
            out["links"].append((i,target,directory,ids[target]))
            out["lengths"].append((i,target,len(raw),len(docs[target][1])))
        numbers=totals[directory]
        numbers[0]+=1
        numbers[1]+=len(raw)
        numbers[2]+=n
    for j,(number,size,n) in sorted(totals.items()):
        out["folders"].append((j,number,(size+1023)//1024,n))
    assert all(max(max(row) for row in table)<=1000000 for table in out.values())
    return {k:tuple(v) for k,v in out.items()}


if __name__=="__main__":
    for k,v in records().items():
        print(k,len(v),max(max(x) for x in v))
