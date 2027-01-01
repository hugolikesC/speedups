"""One ordinary or specialized Python command. Only run trusted study files."""
import sys


def ordinary(step, state, count):
    for _ in range(count):
        state = step(*state)
    return state


def main(method, path, s, count):
    namespace = {"__name__": "rule_file", "__file__": path}
    with open(path, "rb") as f:
        code = compile(f.read(), path, "exec")
    exec(code, namespace)
    state = namespace["initial"](int(s))
    ticks = int(count)
    if method == "ordinary":
        return ordinary(namespace["step"], state, ticks)
    if method == "specialist":
        return namespace["control"](state, ticks)
    raise ValueError(method)


if __name__ == "__main__":
    print(main(*sys.argv[1:]))
