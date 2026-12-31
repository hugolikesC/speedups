"""Exact totals for a single expression on zero to sixteen indices."""

from itertools import compress, repeat
from operator import add, mul, not_, sub

_INDICES = tuple(range(16))


def solve(n, expr):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if expr == "x":
        return n * (n - 1) // 2

    # A nonzero multiplier sends a subtotal straight to the answer.
    # Zero requests individual values for a pending arithmetic operation.
    work = [(expr, _INDICES[:n], 1)]
    values = []
    answer = 0
    while work:
        node, xs, scale = work.pop()
        while type(node) is tuple:
            if len(node) == 3:
                op, left, right = node
                if scale and op != "*":
                    work.append((right, xs, scale if op == "+" else -scale))
                    node = left
                    continue
                if scale and (type(left) is int or type(right) is int):
                    if type(right) is int:
                        left, right = right, left
                    if not left:
                        break  # This whole subtotal is zero.
                    scale *= left
                    node = right
                    continue

                # The operator resumes after both children have supplied values.
                work.append((op, xs, scale))
                work.append((right, xs, 0))
                node, scale = left, 0
                continue

            _, rel, a, b, c, yes, no = node
            # Normalize to equality or strict less-than on integers.
            if rel in (">=", ">", "!="):
                yes, no = no, yes
            equal = rel in ("==", "!=")
            bound = (rel in ("<=", ">")) - c
            if len(xs) == 1 or not (a or b):
                x = xs[0]
                q = (a * x + b) * x
                hit = q == bound if equal else q < bound
                node = yes if hit else no
                continue
            if equal:
                take = [(a * x + b) * x == bound for x in xs]
            else:
                take = [(a * x + b) * x < bound for x in xs]

            if all(take):
                node = yes
            elif not any(take):
                node = no
            elif type(yes) is int and type(no) is int:
                if scale:
                    k = take.count(True)
                    answer += scale * (k * yes + (len(xs) - k) * no)
                else:
                    values.append([yes if flag else no for flag in take])
                break
            else:
                # A split needs reassembly only inside an unfinished product.
                if not scale:
                    work.append((take, xs, 0))
                work.append((no, tuple(compress(xs, map(not_, take))), scale))
                xs = tuple(compress(xs, take))
                node = yes
        else:
            # Descent ended at a leaf or a pending operation. A break
            # above means the entire subtree has already been handled.
            if type(node) is int:
                value = node
            elif node == "x":
                value = xs[0] if len(xs) == 1 else xs
            elif type(node) is list:
                # Each branch produces values in its original index order.
                right, left = values.pop(), values.pop()
                y = repeat(left) if type(left) is int else iter(left)
                z = repeat(right) if type(right) is int else iter(right)
                value = [next(y) if flag else next(z) for flag in node]
            else:
                right, left = values.pop(), values.pop()
                fn = mul if node == "*" else add if node == "+" else sub
                if type(left) is int and type(right) is int:
                    value = fn(left, right)
                else:
                    if type(left) is int:
                        left = repeat(left)
                    if type(right) is int:
                        right = repeat(right)
                    value = map(fn, left, right)
            if scale:
                answer += scale * (value * len(xs) if type(value) is int else sum(value))
            else:
                values.append(value)
    return answer
