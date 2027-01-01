"""Translate trusted study rules to a C11 command accepting SEED TICKS.

Run python3 ccontrol.py INPUT.py > control.c, then cc -O3 -std=c11 control.c.
The fast build assumes prevalidated signed 64-bit intermediates and nonzero
divisors. Add -DCHECKED with Clang or GCC to exit 3 on an arithmetic fault.
Translation only parses source. Generated identifiers never use rule text.
"""
import ast
import sys


_PREFIX = r"""#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>

typedef int64_t I;

static I number(const char *s) {
    const char *d = *s == '-' ? s+1 : s;
    if (*d < '0' || *d > '9' || (*d == '0' && d[1])) exit(2);
    char *end;
    errno = 0;
    intmax_t n = strtoimax(s, &end, 10);
    if (errno || *end || n < INT64_MIN || n > INT64_MAX) exit(2);
    return (I)n;
}
"""

_HELPERS = {
    'quot': """static inline I quot(I a, I b) {
#ifdef CHECKED
    if (!b || (a == INT64_MIN && b == -1)) exit(3);
#endif
    I q = a / b, r = a % b;
    return q - (r != 0 && (a < 0) != (b < 0));
}""",
    'modulo': """static inline I modulo(I a, I b) {
#ifdef CHECKED
    if (!b) exit(3);
#endif
    if (b == -1) return 0;
    I r = a % b;
    return r && (a < 0) != (b < 0) ? r + b : r;
}""",
}
for _name, _symbol in [('add', '+'), ('sub', '-'), ('mul', '*')]:
    _HELPERS[_name] = f"""static inline I {_name}(I a, I b) {{
#ifdef CHECKED
    I result;
    if (__builtin_{_name}_overflow(a, b, &result)) exit(3);
    return result;
#else
    return a {_symbol} b;
#endif
}}"""

_OP = {ast.Add: 'add', ast.Sub: 'sub', ast.Mult: 'mul',
       ast.FloorDiv: 'quot', ast.Mod: 'modulo'}
_CMP = {ast.Eq: '==', ast.NotEq: '!=', ast.Lt: '<', ast.LtE: '<=',
        ast.Gt: '>', ast.GtE: '>='}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def translate(source: str) -> str:
    functions = {}
    for f in ast.parse(source).body:
        if isinstance(f, ast.FunctionDef) and f.name in ('initial', 'step'):
            require(f.name not in functions, 'duplicate rule')
            a = f.args
            require(not (f.decorator_list or a.defaults or a.kwonlyargs or a.kwarg
                         or a.vararg or a.posonlyargs), 'invalid signature')
            functions[f.name] = f
    require(len(functions) == 2, 'expected initial and step')
    require([a.arg for a in functions['initial'].args.args] == ['seed'], 'expected initial(seed)')
    width = len(functions['step'].args.args)
    require(1 <= width <= 16, 'invalid width')
    used = set()

    def binary(op, left, right):
        name = _OP.get(type(op))
        require(name, 'invalid arithmetic operator')
        used.add(name)
        return f'{name}({left}, {right})'

    def function(f):
        params = [a.arg for a in f.args.args]
        names = {name: f'v{i}' for i, name in enumerate(params)}
        require(len(names) == len(params), 'duplicate parameter')
        signature = ', '.join('I ' + v for v in names.values())
        lines = []
        temps = []

        def expr(t, known, test=False):
            def value(x):
                return expr(x, known)

            if isinstance(t, ast.Constant):
                require(type(t.value) is int and 0 <= t.value < 2**63, 'invalid integer')
                return f'INT64_C({t.value})'
            if isinstance(t, ast.Name):
                require(t.id in known, 'unassigned variable')
                return names[t.id]
            if isinstance(t, ast.BinOp):
                return binary(t.op, value(t.left), value(t.right))
            if isinstance(t, ast.UnaryOp):
                if isinstance(t.op, ast.Not):
                    return f'(!({expr(t.operand, known, True)}))'
                if isinstance(t.op, ast.UAdd):
                    return value(t.operand)
                if isinstance(t.op, ast.USub):
                    if (isinstance(t.operand, ast.Constant) and type(t.operand.value) is int
                            and t.operand.value == 2**63):
                        return 'INT64_MIN'
                    return binary(ast.Sub(), '0', value(t.operand))
            if isinstance(t, ast.IfExp):
                return f'({expr(t.test, known, True)} ? {value(t.body)} : {value(t.orelse)})'
            if isinstance(t, ast.Compare):
                terms = [value(x) for x in [t.left, *t.comparators]]
                require(all(type(op) in _CMP for op in t.ops), 'invalid comparison')
                pred = ' && '.join(f'{x} {_CMP[type(op)]} {y}'
                                   for x, op, y in zip(terms, t.ops, terms[1:]))
                return pred if test and len(t.ops) == 1 else '(' + pred + ')'
            if isinstance(t, ast.BoolOp):
                both = isinstance(t.op, ast.And)
                if test:
                    op = ' && ' if both else ' || '
                    return '(' + op.join(expr(v, known, True) for v in t.values) + ')'
                # In a value position Python returns the selected operand.
                result = value(t.values[-1])
                for v in reversed(t.values[:-1]):
                    if both:
                        result = f'({value(v)} ? {result} : 0)'
                    else:
                        tmp = f't{len(temps)}'
                        temps.append(tmp)
                        result = f'(({tmp} = {value(v)}) ? {tmp} : {result})'
                return result
            raise ValueError('invalid integer expression')

        def block(stmts, known, pad):
            for t in stmts:
                if isinstance(t, ast.If):
                    lines.append(pad + f'if ({expr(t.test, known, True)}) {{')
                    yes = block(t.body, known.copy(), pad + '    ')
                    if t.orelse:
                        lines.append(pad + '} else {')
                        known = block(t.orelse, known.copy(), pad + '    ')
                    lines.append(pad + '}')
                    known = known & yes
                    continue
                if isinstance(t, ast.Assign) and len(t.targets) == 1:
                    target = t.targets[0]
                    right = expr(t.value, known)
                elif isinstance(t, ast.AugAssign):
                    target = t.target
                    right = binary(t.op, expr(target, known), expr(t.value, known))
                else:
                    raise ValueError('invalid statement')
                require(isinstance(target, ast.Name), 'invalid target')
                var = names.setdefault(target.id, f'v{len(names)}')
                lines.append(pad + f'{var} = {right};')
                known.add(target.id)
            return known

        ret = f.body[-1]
        require(isinstance(ret, ast.Return) and isinstance(ret.value, ast.Tuple)
                and len(ret.value.elts) == width, 'expected terminal state tuple')
        known = block(f.body[:-1], set(params), '    ')
        outputs = ', '.join(expr(e, known) for e in ret.value.elts)
        locals_ = list(names.values())[len(params):] + temps
        if locals_:
            lines.insert(0, '    I ' + ', '.join(locals_) + ';')
        lines.append('    return (State){{' + outputs + '}};')
        return f'static inline State {f.name}({signature}) {{\n' + '\n'.join(lines) + '\n}'

    initial = function(functions['initial'])
    step = function(functions['step'])
    fields = ', '.join(f's.v[{i}]' for i in range(width))
    fmt = ', '.join(['%" PRId64 "'] * width) + (',' if width == 1 else '')
    main = f"""int main(int argc, char **argv) {{
    if (argc != 3) return 2;
    I seed = number(argv[1]), ticks = number(argv[2]);
    if (ticks < 0 || ticks > 100000000) return 2;
    State s = initial(seed);
    for (I i = 0; i < ticks; ++i) s = step({fields});
    if (printf("({fmt})\\n", {fields}) < 0 || fflush(stdout)) return 4;
    return 0;
}}"""
    return '\n\n'.join([_PREFIX, *(_HELPERS[k] for k in sorted(used)),
                         f'typedef struct {{ I v[{width}]; }} State;', initial, step, main]) + '\n'


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: ccontrol.py INPUT.py')
    with open(sys.argv[1], encoding='utf8') as file:
        sys.stdout.write(translate(file.read()))
