"""Extract the immutable expression tree of a validated cost comprehension."""

from ast import (Add, BinOp, Constant, Eq, Gt, GtE, Lt, LtE, Mult, Name,
                 NotEq, Sub, UnaryOp, parse as _syntax)


_SYMBOL = {Add: "+", Sub: "-", Mult: "*", Lt: "<", LtE: "<=", Eq: "==",
           NotEq: "!=", GtE: ">=", Gt: ">"}


def _expression(node, params):
    kind = type(node)
    if kind is Name:
        name = node.id
        return "x" if name == "x" else params[name]
    if kind is BinOp:
        return (_SYMBOL[type(node.op)], _expression(node.left, params),
                _expression(node.right, params))
    if kind is Constant:
        return node.value
    if kind is UnaryOp:
        # The sole allowed unary operation is a signed decimal literal.
        return -node.operand.value

    # Only a conditional remains. Read its three coefficients directly.
    test = node.test
    quadratic = test.left
    last = quadratic.right
    if type(last) is Name:
        terms = quadratic.left
        first = terms.left.left
        second = terms.right.left
    else:
        # Parentheses can group the last two terms together.
        first = quadratic.left.left
        second = last.left.left
        last = last.right
    if type(first) is BinOp:
        # With a*x*x the first factor is in a*x. With a*(x*x) it is a.
        first = first.left
    return ("if", _SYMBOL[type(test.ops[0])],
            params[first.id], params[second.id], params[last.id],
            _expression(node.body, params), _expression(node.orelse, params))


def parse(source, params):
    comprehension = _syntax(source.strip(" "), mode="eval").body.args[0]
    return params["n"], _expression(comprehension.elt, params)
