"""One call, no result cache, reading the original function from a trusted file."""
import sys
from time import perf_counter_ns


def main(path, mode, layer, engine, seed, size):
    with open(path, "rb") as stream:
        source = stream.read()
    seed, size = int(seed), int(size)
    if mode == "plain" or mode == "expert":
        namespace = {"__name__": "isolated", "__file__": path}
        exec(compile(source, path, "exec"), namespace)
        solve = namespace["solve" if mode == "plain" else "control"]
        t0 = t1 = perf_counter_ns()
        answer = solve(seed, size)
    elif mode == "source" or mode == "installed":
        t0 = perf_counter_ns()
        sys.path[:0] = [layer, engine]
        import instant_loop
        import stepfast_native
        t1 = perf_counter_ns()
        answer = instant_loop.run(source, "solve", seed, size)
    else:
        raise ValueError(mode)
    end = perf_counter_ns()
    print(t1 - t0, end - t1)
    print(repr(answer))


if __name__ == "__main__":
    main(*sys.argv[1:])
