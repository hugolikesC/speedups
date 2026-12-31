"""Read a valid affine assignment block without executing it."""

from ast import (Add, Assign, AugAssign, BinOp, Constant, Mult, Name, Sub,
                 Tuple, USub, UnaryOp, parse as _syntax)
from struct import Struct


def _form(node, rows):
    """Return the packed form and whether its syntax contains a variable."""
    kind = type(node)
    if kind is Name:
        return rows[node.id], True
    if kind is Constant and type(node.value) is int:
        return node.value, False
    if kind is UnaryOp and type(node.op) is USub:
        literal = node.operand
        if type(literal) is Constant and type(literal.value) is int:
            return -literal.value, False
    if kind is BinOp:
        a, va = _form(node.left, rows)
        b, vb = _form(node.right, rows)
        op = type(node.op)
        if op is Add:
            return a + b, va or vb
        if op is Sub:
            return a - b, va or vb
        if op is Mult and not (va and vb):
            return a * b, va or vb
    raise ValueError("Expected affine integer arithmetic")


def parse(source, names):
    """Return ordered coefficient rows with the constant in the last slot."""
    width = len(names) + 1
    # Evaluate linear forms at distinct powers of 2**32. Integer constants
    # already occupy the units position. Never mask an intermediate result.
    rows = {name: 1 << (32 * power)
            for power, name in enumerate(reversed(names), 1)}

    for line in _syntax(source).body:
        if type(line) is Assign and len(line.targets) == 1:
            target = line.targets[0]
            if type(target) is Name:
                rows[target.id] = _form(line.value, rows)[0]
            elif type(target) is Tuple and type(line.value) is Tuple:
                values = [_form(item, rows)[0] for item in line.value.elts]
                if len(values) != len(target.elts):
                    raise ValueError("Expected equal assignment arity")
                for dest, value in zip(target.elts, values):
                    rows[dest.id] = value
            else:
                raise ValueError("Expected named assignment targets")
        elif type(line) is AugAssign and type(line.target) is Name:
            key = line.target.id
            value, variable = _form(line.value, rows)
            op = type(line.op)
            if op is Add:
                rows[key] += value
            elif op is Sub:
                rows[key] -= value
            elif op is Mult and not variable:
                rows[key] *= value
            else:
                raise ValueError("Expected affine update")
        else:
            raise ValueError("Expected an assignment")

    # Adding the half-base in every position yields separate unsigned
    # digits. Toggle those high bits to obtain signed big-endian words.
    bias = int.from_bytes(b'\x80\x00\x00\x00' * width, 'big')
    unpack = Struct('>' + 'i' * width).unpack
    size = 4 * width
    return tuple(unpack(((rows[name] + bias) ^ bias).to_bytes(size, 'big'))
                 for name in names)
