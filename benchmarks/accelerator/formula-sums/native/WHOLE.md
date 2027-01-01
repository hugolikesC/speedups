# Reading whole formulas and comparing them with tailored code

The [arithmetic study](PLAN.md) starts with prepared tokens or numbers. This follow-up asks what happens when a program receives a whole expression and its integer inputs.

## Recognise the structure

Try 24 ways of separating the parts of a generator sum. Each receives up to 320 tokens in memory. It separates one or two ranges, a payment and optional comparisons or alternative charge. The arithmetic stage checks the individual pieces separately. Require agreement with an independent model on valid programs, variations in parentheses and spaces, malformed structure, truncated inputs and invalid operators. Exclude any method that panics, mutates its input or returns the wrong structure. Use the same selection rule as for the arithmetic readers, with seven shuffled blocks, a reversed pass and the 72 original formulas followed by 72 transfer formulas.

## End-to-end comparison

Choose methods on the first set and keep them fixed. The new [24 examples](examples) ask six questions each about switching prices, rounded pack counts, two concurrent schedules and constrained grids. [Each tailored alternative](specialists) was written independently of the corresponding task author with access to its question and input generator. It can rely on restrictions that a general tool cannot assume. Validate the original loop, the tailored code and both Python readers for small inputs. Cross-check both exact methods and the native program on larger cases, and compare every timed answer to a known value.

Give each program a file with one short formula and its parameters. Use the native command, Python's general formula reader, a direct Python loop and a Python implementation specialized to the question. The tailored and direct programs need only read the parameters and run a predefined function. Count startup, reading, parsing, calculation, collecting the printed answer and exit. Exclude installation and file generation. No prior process or application index may be reused. File pages and prepared Python bytecode may be warm.

- Use three sizes. One-dimensional questions have 8, 200,000 and 1,000,000 terms. Grids use 3 × 4, 640 × 480 and 1,600 × 1,200. Python uses CPython 3.13 and 3.15. Use the input seeds in [planning.py](planning.py) plus the question index.
- Use three shuffled timing blocks per job, reversing the order of jobs and programs in the second pass. Use a different input seed each pass. Time all four programs in each block, including fresh native launches per Python environment.
- Report ratios of summed per-job medians, wins and the worst individual comparison. Require at least 1.10× in both passes per environment and avoid claims across unrelated tasks or languages. Include a separate comparison of the calculations in memory so that differences due to process startup are visible.

## Additional same-language control

Retain all four planned programs and add a fifth measurement per block. This is a compiled Go implementation written for one particular question without any general expression parsing. The same executable contains all 24 tailored functions. It receives the question identifier on the command line, reads the same file as the general native program, ignores the source field and decodes the parameters. Its assumptions cover the workload generator for the benchmark sizes only. Keep its results separate to show the cost of a general expression interface on the same platform. Use the same five methods for in-memory checks starting from the supplied expression string and parameter map. Also retest earlier jobs from the combined command separately so that adding another operation cannot conceal a regression.
