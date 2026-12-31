"""Read the restricted syntax of a conditional sum as data."""
import ast
import keyword

from .piecewise import _validate

# Built-in names across supported CPython 3.10 through 3.15, including
# the site helpers absent under -S. Do not depend on a caller's interpreter state.
_RESERVED = frozenset("""
ArithmeticError AssertionError AttributeError BaseException BaseExceptionGroup
BlockingIOError BrokenPipeError BufferError BytesWarning ChildProcessError
ConnectionAbortedError ConnectionError ConnectionRefusedError ConnectionResetError
DeprecationWarning EOFError Ellipsis EncodingWarning EnvironmentError Exception
ExceptionGroup False FileExistsError FileNotFoundError FloatingPointError FutureWarning
GeneratorExit IOError ImportCycleError ImportError ImportWarning IndentationError
IndexError InterruptedError IsADirectoryError KeyError KeyboardInterrupt LookupError
MemoryError ModuleNotFoundError NameError None NotADirectoryError NotImplemented
NotImplementedError OSError OverflowError PendingDeprecationWarning PermissionError
ProcessLookupError PythonFinalizationError RecursionError ReferenceError ResourceWarning
RuntimeError RuntimeWarning StopAsyncIteration StopIteration SyntaxError SyntaxWarning
SystemError SystemExit TabError TimeoutError True TypeError UnboundLocalError
UnicodeDecodeError UnicodeEncodeError UnicodeError UnicodeTranslateError UnicodeWarning
UserWarning ValueError Warning ZeroDivisionError abs aiter all anext any ascii bin bool
breakpoint bytearray bytes callable chr classmethod compile complex copyright credits
delattr dict dir divmod enumerate eval exec exit filter float format frozendict frozenset
getattr globals hasattr hash help hex id input int isinstance issubclass iter len license
list locals map max memoryview min next object oct open ord pow print property quit range
repr reversed round sentinel set setattr slice sorted staticmethod str sum super tuple type
vars zip
""".split())

_OPERATORS = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}
_COMPARISONS = {ast.Lt: "<", ast.LtE: "<=", ast.Eq: "==", ast.NotEq: "!=",
                ast.GtE: ">=", ast.Gt: ">"}


def _name(node, expected):
    return isinstance(node, ast.Name) and node.id == expected


def _call(node, name):
    return (isinstance(node, ast.Call) and _name(node.func, name) and
            not node.keywords and len(node.args) == 1)


def read(source, params):
    if type(source) is not str or type(params) is not dict:
        raise TypeError("expected a plain expression string and parameter dictionary")
    if not 1 <= len(source) <= 1024 or not source.isascii():
        raise ValueError("use at most 1024 ASCII characters")
    if any(not (ch.isalnum() or ch in "_ ()+-*<>!=") for ch in source):
        raise ValueError("unexpected character in sum")
    if not 1 <= len(params) <= 64:
        raise ValueError("expected 1 to 64 parameters")
    for key, value in params.items():
        if type(key) is not str or type(value) is not int:
            raise TypeError("use plain parameter names and integer values")
        if (not 1 <= len(key) <= 1024 or not key.isascii() or not key[0].isalpha() or
                not key.isidentifier() or keyword.iskeyword(key) or key == "x" or
                key in _RESERVED):
            raise ValueError("invalid parameter name")
        if abs(value) > 10**30:
            raise ValueError("parameter exceeds coefficient limit")
    if "n" not in params:
        raise ValueError("missing n")
    source = source.strip(" ")
    try:
        root = ast.parse(source, mode="eval").body
    except (SyntaxError, ValueError, RecursionError):
        raise ValueError("invalid sum syntax") from None
    if not _call(root, "sum") or not isinstance(root.args[0], ast.GeneratorExp):
        raise ValueError("expected a sum over x")
    gen = root.args[0]
    if len(gen.generators) != 1:
        raise ValueError("expected exactly one range")
    loop = gen.generators[0]
    if (loop.ifs or loop.is_async or not _name(loop.target, "x") or
            not _call(loop.iter, "range") or not _name(loop.iter.args[0], "n")):
        raise ValueError("expected for x in range(n)")
    used = {"n"}

    def param(node):
        if not isinstance(node, ast.Name) or node.id == "n" or node.id not in params:
            raise ValueError("unknown or misplaced parameter")
        used.add(node.id)
        return params[node.id]

    def literal(node):
        if not isinstance(node, ast.Constant) or type(node.value) is not int:
            raise ValueError("expected a decimal literal")
        raw = source[node.col_offset:node.end_col_offset]
        if not raw.isdecimal() or (len(raw) > 1 and raw.startswith("0")):
            raise ValueError("expected a plain decimal literal without leading zeros")
        return node.value

    def binary(node, op):
        if not isinstance(node, ast.BinOp) or not isinstance(node.op, op):
            raise ValueError("expected a*x*x + b*x + c")
        return node.left, node.right

    def condition(node):
        if (not isinstance(node, ast.Compare) or len(node.ops) != 1 or
                type(node.ops[0]) not in _COMPARISONS or literal(node.comparators[0]) != 0):
            raise ValueError("expected a single comparison with zero")
        terms, c = binary(node.left, ast.Add)
        square, linear = binary(terms, ast.Add)
        ax, x1 = binary(square, ast.Mult)
        a, x2 = binary(ax, ast.Mult)
        b, x3 = binary(linear, ast.Mult)
        if not all(_name(x, "x") for x in (x1, x2, x3)):
            raise ValueError("expected a*x*x + b*x + c")
        coeff = param(a), param(b), param(c)
        if len({a.id, b.id, c.id}) != 3:
            raise ValueError("use distinct coefficient names in each condition")
        return (_COMPARISONS[type(node.ops[0])], *coeff)

    def tree(node, depth):
        if depth > 24:
            raise ValueError("expression exceeds depth 24")
        if _name(node, "x"):
            return "x"
        if isinstance(node, ast.Name):
            return param(node)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -literal(node.operand)
        if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
            return (_OPERATORS[type(node.op)], tree(node.left, depth+1), tree(node.right, depth+1))
        if isinstance(node, ast.IfExp):
            return ("if", *condition(node.test), tree(node.body, depth+1), tree(node.orelse, depth+1))
        return literal(node)

    expr = tree(gen.elt, 1)
    if len(used) != len(params):
        raise ValueError("unused parameter")
    _validate(params["n"], expr)
    return params["n"], expr
