"""Independent basis-vector reference for straight-line affine assignments."""
import ast
from importlib.util import module_from_spec, spec_from_file_location
import keyword
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
NAMES=["D","G","R","V","AA","AE","AM","AN","AS","AY","BD","BH","BJ","BO","BP","BQ","BT","BU","BW","BY","CI","CJ","CO","CR"]
sys.path.insert(0,str(HERE.parents[2]))
from speedups.periodic import advance, _reference


def load(folder,name):
    files={"readers":"reader","applications":"workload","new":"workload",
           "challenges":"stress","specialists":"specialist"}
    if name not in NAMES:
        raise ValueError(name)
    path=HERE/folder/name/(files[folder]+".py")
    spec=spec_from_file_location(folder+"_"+name,path)
    m=module_from_spec(spec)
    sys.modules[spec.name]=m
    spec.loader.exec_module(m)
    return m


def require(test):
    if not test:
        raise ValueError("outside the affine statement grammar")


def oracle(source,names):
    require(type(names) is tuple and 1<=len(names)<=10)
    for name in names:
        require(type(name) is str and name.isascii() and name.isidentifier()
                and name[0].isalpha() and not keyword.iskeyword(name))
    require(len(names)==len(set(names)))
    require(type(source) is str and 0<len(source)<=1024 and source.isascii())
    require(all(ch.isalnum() or ch in "_ (),*+-=\n" for ch in source))
    lines=source.split("\n")
    require(1<=len(lines)<=12 and all(s and not s.startswith(" ") for s in lines))
    # Evaluate each intermediate on zero and on every unit vector. The flag
    # for syntactic constancy keeps nonlinear expressions out even after a reset.
    n=len(names)
    env={name:tuple(int(j==i) for j in range(-1,n)) for i,name in enumerate(names)}
    used=0
    def apply(op,left,right):
        if isinstance(op,ast.Add):
            return tuple(a+b for a,b in zip(left,right))
        if isinstance(op,ast.Sub):
            return tuple(a-b for a,b in zip(left,right))
        require(isinstance(op,ast.Mult))
        return tuple(a*b for a,b in zip(left,right))
    def expr(node,depth=1):
        nonlocal used
        used+=1
        require(depth<=16 and used<=200)
        if isinstance(node,ast.Name):
            require(node.id in env)
            return env[node.id],False
        if isinstance(node,ast.BinOp):
            left,a=expr(node.left,depth+1)
            right,b=expr(node.right,depth+1)
            require(a or b or not isinstance(node.op,ast.Mult))
            return apply(node.op,left,right),a and b
        sign=1
        if isinstance(node,ast.UnaryOp):
            require(isinstance(node.op,ast.USub))
            sign=-1
            node=node.operand
        require(isinstance(node,ast.Constant) and type(node.value) is int
                and 0<=node.value<=1000000)
        return (sign*node.value,)*(n+1),True
    def row(v):
        return tuple(t-v[0] for t in v[1:])+(v[0],)
    body=ast.parse(source).body
    require(len(body)==len(lines))
    for stmt in body:
        if isinstance(stmt,ast.Assign):
            require(len(stmt.targets)==1)
            key=stmt.targets[0]
        else:
            require(isinstance(stmt,ast.AugAssign))
            key=stmt.target
        if isinstance(key,ast.Tuple):
            require(isinstance(stmt,ast.Assign) and isinstance(stmt.value,ast.Tuple))
            keys,vals=key.elts,stmt.value.elts
            require(2<=len(vals)==len(keys)<=n)
        else:
            keys,vals=(key,),(stmt.value,)
        updates={}
        for name,v in zip(keys,vals):
            require(isinstance(name,ast.Name) and name.id in env and name.id not in updates)
            before=used
            value,constant=expr(v)
            require(used-before<=48)
            if isinstance(stmt,ast.AugAssign):
                require(constant or not isinstance(stmt.op,ast.Mult))
                value=apply(stmt.op,env[name.id],value)
            require(all(abs(x)<=1000000 for x in row(value)))
            updates[name.id]=value
        env.update(updates)
    return tuple(row(env[name]) for name in names)


def typed(v):
    return type(v) is tuple and all(type(x) is int for x in v)


def compiled(v):
    return type(v) is tuple and all(typed(t) for t in v)


def evaluate(reader,source,names,state,ticks):
    return advance(state,(reader(source,names),),ticks)
