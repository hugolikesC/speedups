# Exact sums far from zero

## Question

Can the ordinary loop interface handle polynomial charges when the first position is very large, or the powers exceed the degree supported by an existing calculation? The earlier [large examples](../small-calls/witnesses) include 22 missed opportunities in 178 calls. Inspection showed a coefficient limit in the formula reader in all 22 cases. This is a development target chosen after seeing the failures. Keep the bounds of the public formula interface unchanged.

Try a separate calculation after the existing reader declines. Restrict it to exact integers, addition, subtraction, multiplication, small fixed powers, and one or two independent finite ranges. Bound both the degree and the intermediate coefficients. Prove the shape of the charge before applying any rule. Check answers by a second method.

## Examples and comparisons

Use the 178 original examples with their known answers and 24 [additional programs](applications) written for this question. The extra programs deliberately use this restricted arithmetic and include large starting positions, shifted grids and higher powers. They are a test of coverage within that class. Each supplies a slow loop and a small independent check. Have another contributor write an independent specialist for each program. Contributors can know the study goal. Use ordinary Python for small answers. Also compare the available arithmetic at a trillion positions or cells and beyond, without timing or executing a giant plain loop.

Use a new engine on each call with `Accelerator().run_loop`. Compare it with the 0.40 implementation, ordinary Python and the specialist. At size 8 and 200,000 use all 24 jobs, including any misses. Grid sizes are approximate counts. In a running interpreter include creating an engine, reading the function if needed, choosing a method and returning the result. Keep interpreter and imports ready. Never subtract planning costs. Separately measure one invocation from a new process through exit, including imports, input, printing the answer and waiting for the process. Use empty and separately prepared bytecode directories. File pages may stay in memory. Exclude installation, input generation, encoding the input, bytecode preparation and answer checks. The specialist is available before the clock starts. Its development cost is unknown.

Use CPython 3.13 and 3.15 on one Apple Silicon Mac. Use two passes with different seeds, reverse job and method order for the second pass and take the median of three shuffled blocks per job. Divide sums of per-job medians. Call a comparison a win only when the ratio exceeds 1.10 before rounding in both passes for that interpreter, size and timing boundary. Report absolute times, losses, coverage and worst cases alongside the aggregate. Large inputs without an ordinary comparison get absolute times only. Do not extrapolate a speed ratio from an unmeasured loop.
