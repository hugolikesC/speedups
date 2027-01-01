"""Read one trusted rule and compute exactly one result in this Python process."""
import sys
from time import perf_counter_ns


def direct(step, value, n):
    for _ in range(n):
        value = step(*value)
    return value


def main(directory, method, path, seed, n):
    with open(path, "rb") as f:
        rule = f.read()
    seed, n = int(seed), int(n)
    if method in ("direct", "specialist"):
        scope = {"__name__": "rule_file", "__file__": path}
        exec(compile(rule, path, "exec"), scope)
        first, step, control = scope["initial"], scope["step"], scope["control"]
        if method == "direct":
            t0 = t1 = perf_counter_ns()
            result = direct(step, first(seed), n)
        else:
            t0 = t1 = perf_counter_ns()
            result = control(first(seed), n)
    elif method in ("ctypes", "native"):
        t0 = perf_counter_ns()
        sys.path.insert(0, directory)
        if method == "native":
            import stepfast_native as engine
        else:
            from stepfast import StepFast
            engine = StepFast()
        t1 = perf_counter_ns()
        result = engine.run(rule, seed, n)
    else:
        raise ValueError(method)
    t2 = perf_counter_ns()
    print(t1 - t0, t2 - t1)
    print(result)


if __name__ == "__main__":
    main(*sys.argv[1:])
