# How expensive is the first native sum?

The [installed Python comparison](../sum-query/RESULTS.md) found that planning and interpreter startup often outweighed the savings on short jobs. This study asks whether one compiled command can reduce that cost. It must parse the expression, check the data and compute the exact answer before exiting. The [pilot](https://github.com/hugolikesC/speedups/tree/ed4dcd44545105d10f889e67e4fb899034218024/benchmarks/accelerator/query-command) used the two earliest available engines. Choose a new build by the following rule.

## Selection

The development pool consists of 12 complete solvers and 12 checked solvers. Each complete solver must handle arbitrary-size answers on the stated domain. A checked solver can decline when its intermediate arithmetic does not fit. No incorrect returned value is acceptable. First run [612 regression problems](cases.py), then [192 extra arithmetic checks](stress.py) and each candidate’s own tests. A bug must be fixed and the checks rerun before timing.

Collect five shuffled blocks of all 24 methods on 124 familiar inputs. The first 96 use 24 familiar synthetic queries at 1, 4, 64 and 512 rows per input table before shortening by each generator. Another 24 use the published document questions. Four use the independent-list control with 1, 16, 64 or 96 rows per table. Within this screen only, all methods see loaded rows and a parsed expression. Include the cost of forming all products, indexes and summaries in each call. The [scoring script](screen.py) ranks complete solvers by the sum of their 124 medians. Use the faster complete method as fallback. Break ties alphabetically.

For each checked method sum the same per-job medians, adding the chosen complete solver’s median on every job with a decline. The estimate intentionally charges both attempts. Only enable a checked method if the best such sum is at least 5% lower than that of the fastest complete solver. Otherwise run that complete method directly. Freeze the release source and manifest before opening the new generator set. Record all declines on each set. The arithmetic screen alone gives no evidence of an improvement from process launch.

## Command comparison

The primary subject A is the selected compiled command. Pass the expression as an argument, the prepared JSON file as a second argument, and capture the resulting integer and newline. Build with the standard library and without cgo. Validate each possible selection through tests including signs, equal keys, empty tables, large inputs, duplicate physical rows and intermediate overflow. The package does not execute any expression text.

Compare the following methods.

* P uses the portable 0.24.0 wheel and its normal row checks in a fresh Python interpreter. It receives the same source and file and writes the same result.
* D evaluates the literal Python generator in a function written before seeing the release selection. It knows its formula. Loading the problem module is part of the command.
* B is the general Go control, using the fastest complete method if A first tries checked arithmetic, or the second complete solver if A uses only one method.
* X is a compiled specialist on the 24 document queries and an independent algebraic shortcut on the four-list control. The specialist knows the expression, so it only needs input validation and its own algorithm. The general control and X share one test executable. A uses the release executable.

Use 24 new generated applications, each with 2 to 4 tables. At each of three scales, assign 4, 512 and 4,096 rows to the two-table jobs, 4, 64 and 240 to three tables, and 4, 20 and 56 to four tables. Compare A, P, D and B. In a separate transfer group use all 24 familiar document questions and the four controlled sizes, adding X. None of those transfer examples are new to selection. Keep their totals separate.

Each pass comprises 100 jobs. Use five fresh processes per command per job, interleaved in shuffled blocks. Reverse both orders for pass two. Change the Python interpreter from 3.13 to 3.15, keeping the same native executables. There are 4,280 measured process starts in total. The timer starts immediately before the subprocess request and ends after output capture and process exit. Preparation of the JSON input, software installation, building executables and subsequent comparison of replies are outside it. File pages, executable pages and installed bytecode may be warm. No service is left running.

For each rival report ratios of summed job medians, wins and losses, and the slowest relative job for A. Test for a consistent win over each rival separately. Require at least a twofold ratio in every reserved size group and both passes with no individual reserved loss over 10%. For X consider document and controlled comparisons separately. A cross-language result combines process startup, arithmetic and implementation differences. It cannot isolate the algorithm. A faster performance on these queries says nothing about programs outside this grammar.
