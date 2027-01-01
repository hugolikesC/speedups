"""Emit a standalone C11 comparison program for a trusted solve(data, seed).

The executable takes a seekable file path and a positive signed 64-bit seed.
Build with cc -std=c11 -O3, adding -DCHECKED for arithmetic checks on Clang
or GCC. Use the unchecked build only after validating the same input.
Translation parses the source without importing or running the fixture.
"""
import ast
from pathlib import Path
import sys

_NATIVE = Path(__file__).resolve().parent.parent / "first-process" / "native"
sys.path.insert(0, str(_NATIVE))
try:
    from ccontrol import _CMP, _HELPERS, _OP, _PREFIX, require
finally:
    sys.path.pop(0)


_READ = r"""#include <limits.h>

_Static_assert(CHAR_BIT == 8, "8-bit bytes required");

static unsigned char *read_input(const char *path, size_t *length) {
    FILE *file = fopen(path, "rb");
    if (!file) exit(2);
    long end = fseek(file, 0, SEEK_END) == 0 ? ftell(file) : -1;
    if (end < 0 || end > 100000000L || (uintmax_t)end > SIZE_MAX ||
        fseek(file, 0, SEEK_SET) != 0) {
        fclose(file);
        exit(2);
    }
    size_t n = (size_t)end;
    unsigned char *data = malloc(n ? n : 1);
    if (!data) {
        fclose(file);
        exit(2);
    }
    int complete = fread(data, 1, n, file) == n && fgetc(file) == EOF && !ferror(file);
    if (fclose(file) != 0 || !complete) {
        free(data);
        exit(2);
    }
    *length = n;
    return data;
}"""


def translate(text: str) -> str:
    """Translate the scalar integer subset, keeping the byte input read-only."""
    functions = [node for node in ast.parse(text).body
                 if isinstance(node, ast.FunctionDef) and node.name == "solve"]
    require(len(functions) == 1, "expected one solve function")
    fn = functions[0]
    args = fn.args
    require([p.arg for p in args.args] == ["data", "seed"]
            and not (args.posonlyargs or args.defaults or args.kwonlyargs or args.vararg
                     or args.kwarg or fn.decorator_list or getattr(fn, "type_params", ())),
            "expected solve(data, seed)")
    body = fn.body
    if ast.get_docstring(fn, clean=False) is not None:
        body = body[1:]
    loops = [i for i, stmt in enumerate(body) if isinstance(stmt, ast.For)]
    require(len(loops) == 1 and isinstance(body[-1], ast.Return), "one loop and final return")
    at = loops[0]
    loop = body[at]
    require(isinstance(loop.iter, ast.Name) and loop.iter.id == "data"
            and isinstance(loop.target, ast.Name) and loop.target.id != "data"
            and not loop.orelse, "expected for x in data")

    used = set()
    names = {"seed": "v0"}
    lines = []

    def local(key):
        require(key != "data", "cannot assign to the byte input")
        return names.setdefault(key, f"v{len(names)}")

    def binary(op, a, b):
        helper = _OP.get(type(op))
        require(helper is not None, "unsupported arithmetic operator")
        used.add(helper)
        return f"{helper}({a}, {b})"

    def emit(node, known, test=False):
        def value(child):
            return emit(child, known)

        if isinstance(node, ast.Name):
            require(node.id in known, "uninitialized or external name")
            return names[node.id]
        if isinstance(node, ast.Constant):
            require(type(node.value) is int and 0 <= node.value < 2**63, "integer literal")
            return f"INT64_C({node.value})"
        if isinstance(node, ast.BinOp):
            return binary(node.op, value(node.left), value(node.right))
        if isinstance(node, ast.UnaryOp):
            if isinstance(node.op, ast.USub):
                if (isinstance(node.operand, ast.Constant)
                        and type(node.operand.value) is int and node.operand.value == 2**63):
                    return "INT64_MIN"
                return binary(ast.Sub(), "0", value(node.operand))
            if isinstance(node.op, ast.UAdd):
                return value(node.operand)
            if test and isinstance(node.op, ast.Not):
                return f"(!({emit(node.operand, known, True)}))"
        if isinstance(node, ast.IfExp):
            cond = emit(node.test, known, True)
            return f"({cond} ? {emit(node.body, known, test)} : {emit(node.orelse, known, test)})"
        if test and isinstance(node, ast.BoolOp):
            joiner = " && " if isinstance(node.op, ast.And) else " || "
            return "(" + joiner.join(emit(v, known, True) for v in node.values) + ")"
        if test and isinstance(node, ast.Compare):
            require(all(type(op) in _CMP for op in node.ops), "unsupported comparison")
            operands = [value(node.left), *(value(c) for c in node.comparators)]
            # Each middle operand is pure. The next pair stays behind C's lazy &&.
            terms = (f"({a} {_CMP[type(op)]} {b})"
                     for a, op, b in zip(operands, node.ops, operands[1:]))
            return "(" + " && ".join(terms) + ")"
        raise ValueError("unsupported integer expression")

    def block(statements, known, pad):
        for stmt in statements:
            if isinstance(stmt, ast.If):
                lines.append(pad + f"if (0 != ({emit(stmt.test, known, True)})) {{")
                yes = block(stmt.body, known.copy(), pad + "    ")
                if stmt.orelse:
                    lines.append(pad + "} else {")
                    known = block(stmt.orelse, known.copy(), pad + "    ")
                lines.append(pad + "}")
                known &= yes
                continue
            if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
                target = stmt.targets[0]
                expr = emit(stmt.value, known)
            elif isinstance(stmt, ast.AugAssign):
                target = stmt.target
                expr = binary(stmt.op, emit(target, known), emit(stmt.value, known))
            else:
                raise ValueError("unsupported statement")
            require(isinstance(target, ast.Name), "expected scalar assignment")
            lines.append(f"{pad}{local(target.id)} = {expr};")
            known.add(target.id)
        return known

    known = block(body[:at], {"seed"}, "    ")
    key = loop.target.id
    lines.append("    for (size_t i = 0; i < length; ++i) {")
    lines.append(f"        {local(key)} = data[i];")
    block(loop.body, known | {key}, "        ")
    lines.append("    }")
    lines.append("    free(data);")
    # An empty file leaves only the initial locals definitely bound.
    known = block(body[at + 1:-1], known, "    ")
    result = body[-1].value
    sequence = isinstance(result, ast.Tuple)
    items = result.elts if sequence else [result]
    require(1 <= len(items) <= 16, "expected one to sixteen integers")
    values = ", ".join(f"(I)({emit(item, known)})" for item in items)
    fmt = ", ".join(['%" PRId64 "'] * len(items))
    if sequence:
        fmt = "(" + fmt + ("," if len(items) == 1 else "") + ")"
    lines.append(f'    if (printf("{fmt}\\n", {values}) < 0 || fflush(stdout)) return 4;')
    lines.extend(["    return 0;", "}"])
    header = [
        "int main(int argc, char **argv) {",
        "    if (argc != 3) return 2;",
        "    I v0 = number(argv[2]);",
        "    if (v0 <= 0) return 2;",
        "    size_t length;",
        "    unsigned char *data = read_input(argv[1], &length);",
    ]
    if len(names) > 1:
        header.append("    I " + ", ".join(list(names.values())[1:]) + ";")
    helpers = [_HELPERS[name] for name in sorted(used)]
    return "\n\n".join([_PREFIX, _READ, *helpers, "\n".join(header + lines)]) + "\n"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: cc_bytes.py SOURCE.py")
    source = Path(sys.argv[1]).read_text(encoding="ascii")
    sys.stdout.buffer.write(translate(source).encode("ascii"))
