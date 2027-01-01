"""Measure the first answer in a clean interpreter on one trusted file."""
import sys
from time import perf_counter_ns


def direct(step,state,n):
    for _ in range(n):
        state = step(*state)
    return state


def main(method,file,seed,ticks,library):
    with open(file,"rb") as f:
        source = f.read()
    seed,ticks = int(seed),int(ticks)
    if method in ("ordinary","specialist"):
        ns = {"__name__":"rule_file","__file__":file}
        exec(compile(source,file,"exec"),ns)
        first = ns["initial"]
        if method=="ordinary":
            step = ns["step"]
            begin = perf_counter_ns()
            result = direct(step,first(seed),ticks)
        else:
            control = ns["control"]
            begin = perf_counter_ns()
            result = control(first(seed),ticks)
    elif method in ("fresh","loaded"):
        # The binding is not imported by the ordinary or specialist process.
        # Reading the bytes is common setup. Neither branch has parsed a rule.
        if method=="fresh":
            begin = perf_counter_ns()
        sys.path.insert(0,sys.argv[1])
        from stepfast import StepFast
        accelerator = StepFast(library)
        if method=="loaded":
            begin = perf_counter_ns()
        result = accelerator.run(source,seed,ticks)
    else:
        raise ValueError(method)
    duration = perf_counter_ns()-begin
    print(duration)
    print(result)


if __name__=="__main__":
    main(*sys.argv[2:])
