# Read one Python function without parsing every neighbour

A first-use wrapper takes time to find the function it is asked to translate. The existing reader opens a regular Python source file of at most 512 KiB, parses the whole file and looks for a top-level definition at the expected line. It discards header expressions, checks the supported statements and compares the loaded instructions, constants, bindings and nested functions with the recompiled candidate.

## Question

Can an optional, bounded excerpt step reduce this cost without changing an answer? Keep the original whole-file reader available for uncertain inputs. Work only on trusted local Python functions. No execution of source strings, user-defined methods during recognition, installed hooks, saved answers, persistent index or timing-based choice of algorithm in the wrapper.

An excerpt is a suggestion. Check the expected starting line and function name, compile to an abstract syntax tree, require a single suitable top-level function and apply the same whole-code comparison before accepting any shortcut. Keep all existing builtin and argument checks. Test unrelated functions, duplicated names, strings, comments and nested definitions. Include malformed and stale source, replaced functions and binding changes. A header, generator body or numeric type that changes the meaning must never take the old shortcut.

## Screening

Compare 24 independent approaches to extracting a function. Each accepts source bytes, a one-based first line and an ASCII name, then supplies bytes or declines. Validate the excerpt against a whole-file parse outside the timer. Mark malformed results and declines separately. A correct excerpt by itself never authorizes a shortcut. Include the price of a whole-file parse after an unusable excerpt when comparing extraction strategies. The project will choose a simple, inspectable implementation using the screening results. Report all participants, including losses. A selected strategy may combine ideas and need not correspond to the fastest isolated extractor.

Use the [first 24 ordinary functions](../routes/applications) for development. Generate modules by combining each function with other source from this project. Use small modules, ordinary source files and a stress case with repeated unrelated definitions. Measure the hit and fallback costs separately. Reserve the [24 differently written functions](../routes/transfer) for end-to-end comparisons once the strategy is fixed. Their structure is already known from earlier work. Do not describe them as independently sampled.

## First call

Compare the existing reader with the candidate on CPython 3.13 and 3.15. Build a wrapper and call it once with each sample. Include source reading, all validation and the calculation or original function. Keep the module's import outside this in-process clock. In a separate launch comparison include interpreter startup, imports, input, calling the wrapper, output and exit. Separate prepared and empty bytecode directories. Verify results after timing. Keep every rejection and all failed performance targets.

Use three shuffled blocks for each timed comparison with order reversed and inputs changed on the second pass. Sum the per-job medians and divide the old time by the new time within one interpreter, boundary and size. Require a ratio of at least 1.10 before rounding in both passes for a gain. Also report the slowest individual cases. Launch measurements compare two versions of the wrapper. They do not establish that wrapping beats the plain function on tiny inputs.
