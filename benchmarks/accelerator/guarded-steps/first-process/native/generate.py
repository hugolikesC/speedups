"""Check a single executable against reproducible integer rules and a Python oracle."""

import argparse
import ast
from pathlib import Path
from random import Random
import subprocess
from tempfile import TemporaryDirectory
from textwrap import dedent, indent


def program(names, start, body, outputs):
    def block(statements, result):
        values = ", ".join(result) + ("," if len(result) == 1 else "")
        lines = dedent(statements).strip() + "\nreturn " + values
        return indent(lines, "    ")

    return (
        '"""How do these integer registers evolve over successive updates?"""\n\n\n'
        'def initial(seed):\n' + block(start, names) + '\n\n\n'
        'def step(' + ', '.join(names) + '):\n' + block(body, outputs) + '\n\n\n'
        'def control(state, ticks):\n'
        '    for _ in range(ticks):\n'
        '        state = step(*state)\n'
        '    return state\n'
    )


def expression(rng, names, depth=2):
    if depth == 0:
        return rng.choice(names + ["2", "7", "31"])
    a = expression(rng, names, depth - 1)
    op = rng.choice(["+", "-", "*", "//", "%"])
    if op in ("//", "%"):
        b = rng.choice(["2", "7", "107", f"({rng.choice(names)} % 23 + 1)"])
    elif op == "*":
        b = rng.choice(["3", "11", f"({rng.choice(names)} % 29 - 14)"])
    else:
        b = expression(rng, names, depth - 1)
    return f"({a} {op} {b})"


def registers(rng, width, cycle=False):
    names = [f"r{i}" for i in range(width)]
    start = "\n".join(
        f"{name} = (seed + {rng.randrange(500)}) % 503 - {rng.randrange(200, 400)}"
        for name in names
    )
    order = names[1:] + names[:1]
    if cycle:
        # A simultaneous rotation with a sign change, of period at most 2 * width.
        return program(names, start, "t = 0 - r0", order[:-1] + ["t"])
    rng.shuffle(order)
    a, b, c = (expression(rng, names) for _ in range(3))
    comparator = rng.choice(["<", "<=", "==", "!=", ">", ">="])
    body = f"""
        t = {a}
        if t {comparator} {b}:
            t += {c}
        else:
            t *= 3
        t = t % 4001 - 2000
    """
    order[rng.randrange(width)] = "t"
    if width > 3 and rng.randrange(2):
        order[-1] = order[0]
    return program(names, start, body, order)


def drift(rng):
    names = ["x", "v", "total", "carry"]
    start = """
        x = seed % 997 - 1000
        v = seed % 73 - 60
        total = 0
        carry = seed % 43 + 1
    """
    body = f"""
        v {rng.choice(["+=", "-="])} {rng.randint(1, 29)}
        x += v
        d = carry % {rng.randint(2, 39)} + 2
        total += x // d
        carry += x % d
    """
    return program(names, start, body, names)


def branches(rng):
    names = ["x", "y", "z"]
    start = """
        x = seed % 103 - 157
        y = seed // 17 % 317
        z = (0 - seed) % 37
    """
    a, b = expression(rng, names), expression(rng, names)
    # The square would overflow. Each guard must skip it even for negative x.
    body = f"""
        d = y % {rng.randint(7, 43)} + 2
        q = x // d
        r = x % d
        large = (65000 + r) * 50000
        if (r < 0 and large * large > 0) or r == 0:
            if q < 0:
                z -= q
            else:
                z += d
        elif x < y and (r % 3 == 1 or q > 0):
            z += {a}
        else:
            z -= {b}
        z = z % 911 - 433
        y = q - z if r < d or large * large < 0 else large * large
        x = r + y if z < 0 else q - y
        x = x % 7919 - 4001
    """
    return program(names, start, body, names)


def overflow(kind, delay):
    # Every evaluated overflow below is checked against Python integers.
    # Include both signs, the exact endpoints, and a transient overflow.
    names = ["x", "n"]
    big = "v = (64000 + x % 61) * 50000"
    wide = "v = (50000 + x % 61) * 50000\nv *= v"
    edge = "v = (2097152 + x % 1) * 2097152"
    prefix, op = (
        (big, "v *= v"),
        (big, "v = v * (0 - v)"),
        (wide, "v += v"),
        (wide, "v = (0 - v) - v"),
        (wide, "v = (v + v) - v"),
        (wide, "v = (0 - v) * 2"),
        (edge, "v *= 2097152"),
        (edge, "v = (0 - v) * 2097152\nv -= 1"),
    )[kind % 8]
    bad = prefix + "\n" + op + "\nx = v"
    start = "x = seed % 97\nn = 0"
    body = "n += 1"
    if delay is None:
        start += "\nif seed == 100000000:\n" + indent(bad, "    ")
    else:
        body += f"\nif n == {delay}:\n" + indent(bad, "    ")
    return program(names, start, body, names)


def generate(index):
    # A prefix of the panel is unchanged when --cases increases.
    rng = Random(708011 + index)
    group, slot = divmod(index, 8)
    seed = rng.choice([0, 100000000, rng.randrange(100000001), rng.randrange(100000001)])
    small = rng.randint(1, 39)
    long = rng.randint(8111, 8273)
    if slot == 0:
        return registers(rng, 2 + group % 11), seed, 8, False
    if slot == 1:
        return drift(rng), seed, long, False
    if slot in (2, 3):
        # Pair every rejection with an accepted run of the identical source.
        # Change just the seed for an initial failure or stop one tick earlier.
        fail = slot == 3
        pair = Random(908033 + group)
        delay = (None, 1, pair.randint(2, 39), pair.randint(8111, 8273))[group % 4]
        source = overflow(group, delay)
        if delay is None:
            return source, 100000000 if fail else 0, 1, fail
        return source, pair.randrange(100000001), delay if fail else delay - 1, fail
    if slot == 4:
        return registers(rng, 12 - group % 11, cycle=True), seed, long, False
    if slot == 5:
        return registers(rng, 1), seed, 0 if group % 4 == 0 else small, False
    if slot == 6:
        return (branches(rng) if group % 2 else registers(rng, 12)), seed, long, False
    return branches(rng), seed, small, False


class CheckArithmetic(ast.NodeTransformer):
    """Instrument each evaluated operation without touching lazy control flow."""

    def visit_AugAssign(self, node):
        old = ast.Name(id=node.target.id, ctx=ast.Load())
        value = self.visit_BinOp(ast.BinOp(old, node.op, node.value))
        return ast.Assign([node.target], value)

    def visit_BinOp(self, node):
        self.generic_visit(node)
        return ast.Call(ast.Name("checked", ast.Load()), [node], [])


def oracle(source, seed, ticks, must_fail):
    def checked(result):
        if not -(1 << 63) <= result < (1 << 63):
            raise OverflowError
        if not must_fail and abs(result) >= (1 << 56):
            raise ValueError("generated arithmetic is too close to an i64 limit")
        return result

    tree = ast.fix_missing_locations(CheckArithmetic().visit(ast.parse(source)))
    scope = {"__builtins__": {}, "checked": checked}
    exec(compile(tree, "<generated rule>", "exec"), scope)
    step = scope["step"]
    try:
        state = scope["initial"](seed)
        for _ in range(ticks):
            state = step(*state)
    except OverflowError:
        if must_fail:
            return None
        raise ValueError("unexpected overflow in generated success case") from None
    if must_fail:
        raise ValueError("generated overflow case did not overflow")
    return (repr(state) + "\n").encode("ascii")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    parser.add_argument("--cases", type=int, default=96)
    args = parser.parse_args()
    if args.cases < 1:
        parser.error("--cases must be positive")
    exe = str(args.exe.absolute())
    overflows = 0
    with TemporaryDirectory(prefix="integer-rules-") as directory:
        for index in range(args.cases):
            source, seed, ticks, must_fail = generate(index)
            expected = oracle(source, seed, ticks, must_fail)
            rule = Path(directory) / f"case{index}.py"
            rule.write_bytes(source.encode("ascii"))
            command = [exe, str(rule), str(seed), str(ticks)]
            result = subprocess.run(command, capture_output=True, stdin=subprocess.DEVNULL)
            if must_fail:
                overflows += 1
                # A process killed by a signal did not report an orderly error.
                passed = result.returncode > 0 and result.stdout == b""
            else:
                passed = result.returncode == 0 and result.stdout == expected
            if not passed:
                wanted = "error exit and empty stdout" if must_fail else repr(expected)
                raise SystemExit(
                    f"Case {index}, seed {seed}, ticks {ticks}, expected {wanted}\n"
                    f"Exit {result.returncode}, stdout {result.stdout[:256]!r}, "
                    f"stderr {result.stderr[:512]!r}\n{source}"
                )
    print(f"Passed {args.cases} cases, {args.cases - overflows} exact outputs, "
          f"{overflows} expected overflows")


if __name__ == "__main__":
    main()
