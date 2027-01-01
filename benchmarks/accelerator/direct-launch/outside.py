"""Read one command's files and produce the same output through the module."""
import sys

_,folder,*args=sys.argv
sys.path.insert(0,folder)
import firststep

with open(args[1],"rb") as src:
    code=src.read()
if args[0]=="bytes":
    with open(args[3],"rb") as stream:
        data=stream.read()
    value=firststep.run(code,args[2],data,int(args[4]))
elif args[0]=="range":
    value=firststep.run(code,args[2],int(args[3]),int(args[4]))
else:
    assert args[0]=="step"
    value=firststep.step(code,int(args[2]),int(args[3]))
print(value)
