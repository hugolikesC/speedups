"""C11 reference path for the trusted two-argument loop fixtures only."""
import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[3]))
from ccontrol import _PREFIX, _HELPERS, _OP, _CMP, require


def translate(source):
    functions = [f for f in ast.parse(source).body if isinstance(f, ast.FunctionDef) and f.name=="solve"]
    require(len(functions)==1, "missing solve")
    fn = functions[0]
    require([p.arg for p in fn.args.args]==["seed","n"], "signature")
    used = set()
    names = {"seed":"v0", "n":"v1"}
    out = []

    def cvar(k):
        return names.setdefault(k, "v"+str(len(names)))

    def operation(op, a, b):
        name = _OP[type(op)]
        used.add(name)
        return f"{name}({a}, {b})"

    def emit(e, known, test=False):
        def num(z):
            return emit(z,known)
        if type(e) is ast.Name:
            require(e.id in known,"undefined variable")
            return names[e.id]
        if type(e) is ast.Constant:
            require(type(e.value) is int and 0<=e.value<2**63,"literal")
            return f"INT64_C({e.value})"
        if type(e) is ast.UnaryOp:
            if type(e.op) is ast.USub:
                if type(e.operand) is ast.Constant and e.operand.value==2**63:
                    return "INT64_MIN"
                return operation(ast.Sub(),"0",num(e.operand))
            if type(e.op) is ast.UAdd:
                return num(e.operand)
            if type(e.op) is ast.Not and test:
                return f"(!({emit(e.operand,known,True)}))"
        if type(e) is ast.IfExp:
            return "("+emit(e.test,known,True)+" ? "+emit(e.body,known,test)+" : "+emit(e.orelse,known,test)+")"
        if type(e) is ast.BinOp:
            return operation(e.op,num(e.left),num(e.right))
        if test and type(e) is ast.BoolOp:
            sep = " && " if type(e.op) is ast.And else " || "
            return "("+sep.join(emit(x,known,True) for x in e.values)+")"
        if test and type(e) is ast.Compare and len(e.ops)==1:
            return "("+num(e.left)+" "+_CMP[type(e.ops[0])]+" "+num(e.comparators[0])+")"
        raise ValueError("unsupported expression")

    def block(body, known, indent):
        for stmt in body:
            if type(stmt) is ast.If:
                out.append(indent+"if (0 != ("+emit(stmt.test,known,True)+")) {")
                yes = block(stmt.body,known.copy(),indent+"    ")
                if stmt.orelse:
                    out.append(indent+"} else {")
                    known = block(stmt.orelse,known.copy(),indent+"    ")
                out.append(indent+"}")
                known &= yes
            else:
                if type(stmt) is ast.Assign and len(stmt.targets)==1:
                    target = stmt.targets[0]
                    text = emit(stmt.value,known)
                elif type(stmt) is ast.AugAssign:
                    target = stmt.target
                    text = operation(stmt.op,emit(target,known),emit(stmt.value,known))
                else:
                    raise ValueError("unsupported statement")
                require(type(target) is ast.Name, "assignment")
                out.append(indent+cvar(target.id)+" = "+text+";")
                known.add(target.id)
        return known

    loc, = [i for i,s in enumerate(fn.body) if type(s) is ast.For]
    loop = fn.body[loc]
    require(type(loop.target) is ast.Name and not loop.orelse and type(loop.iter) is ast.Call
            and type(loop.iter.func) is ast.Name and loop.iter.func.id=="range"
            and len(loop.iter.args)==1 and type(loop.iter.args[0]) is ast.Name
            and loop.iter.args[0].id=="n" and not loop.iter.keywords,"expected range(n)")
    known = block(fn.body[:loc],set(names),"    ")
    out.append("    I ticks = v1;")
    out.append("    for (I i = 0; i < ticks; ++i) {")
    out.append("        "+cvar(loop.target.id)+" = i;")
    block(loop.body,known | {loop.target.id},"        ")
    out.append("    }")
    known = block(fn.body[loc+1:-1],known,"    ")
    last = fn.body[-1]
    require(type(last) is ast.Return,"terminal return")
    sequence = type(last.value) is ast.Tuple
    expressions = last.value.elts if sequence else [last.value]
    values = ", ".join(emit(e,known) for e in expressions)
    fmt = ", ".join(['%" PRId64 "']*len(expressions))
    if sequence:
        fmt = "("+fmt+("," if len(expressions)==1 else "")+")"
    out.append(f'    if (printf("{fmt}\\n", {values}) < 0 || fflush(stdout)) return 4;')
    out.extend(["    return 0;","}"])
    signature = ["int main(int argc, char **argv) {","    if (argc != 3) return 2;",
                 "    I v0 = number(argv[1]), v1 = number(argv[2]);",
                 "    if (v1 < 0 || v1 > 100000000) return 2;"]
    if len(names)>2:
        signature.append("    I "+", ".join(list(names.values())[2:])+";")
    return "\n\n".join([_PREFIX,*(_HELPERS[k] for k in sorted(used)),"\n".join(signature+out)])+"\n"


if __name__=="__main__":
    path, = sys.argv[1:]
    sys.stdout.write(translate(Path(path).read_text(encoding="ascii")))
