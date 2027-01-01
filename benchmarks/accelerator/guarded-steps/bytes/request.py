"""Fresh command using the original, trusted function or the supplied alternative."""
from sys import argv
from time import perf_counter_ns

_,path,name,file,value=argv
seed=int(value)
with open(path,"rb") as stream:
    source=stream.read()
with open(file,"rb") as stream:
    data=stream.read()
scope={"__name__":"bench","__file__":path}
exec(compile(source,path,"exec"),scope)
function=scope[name]
t=perf_counter_ns()
answer=repr(function(data,seed))
elapsed=perf_counter_ns()-t
print(name,elapsed)
print(answer)
