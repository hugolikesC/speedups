# How much does Python pay to reach the engine?

The ordinary `ctypes` wrapper loads several Python modules on first use. In the [earlier comparison](../PLAN.md) the gap between that first call and an already loaded library cost several milliseconds even for eight updates. This experiment changes how the caller reaches the same shared library. The rule reader, compiler, proof engine, interpreter, inputs and return type stay the same.

Use a local install of a CPython stable-ABI extension and the original wrapper in the same folder, with the same shared library. No daemon, rule-specific compilation, persistent result cache or second call. No rule-specific Python wrapper on the native path. Test all 54 previously seen files. This panel measures an engineering change on familiar data. It does not provide a new blind test of the accelerator.

## Protocol

- Use 8 and 1,000,000 ticks for every program, with seed 22,906,633 on the first pass and 40,151,893 on the second, plus the zero-based position within panels A to F in numeric order.
- Every trial runs a new `python -IBS -bb` command. Shuffle cases and three independent blocks of four methods. Reverse cases and observations in the second pass. Read rule bytes and convert arguments first. No prior imports of either binding in the child. No bytecode is written. Operating-system caches may be warm.
- Both engine paths start the first-use clock before adding the library directory, importing, loading and evaluating the rule. Mark the moment the binding is ready. Stop immediately after the first Python tuple. The difference separates setup from the actual first run inside this same process.
- Ordinary Python and the supplied solution start with their functions ready. They must still form their initial state. Use the better of their two medians for each job. Time the whole command separately for all four paths from the parent, including process creation, the file read, reporting the tuple and exit. No ratio crosses clocks.
- Check every tuple against a literal replay and the independently supplied solution. Use the median of three measurements per method and job, and the ratio of the sums over equally weighted jobs. For the first answer, take the median of each observation's total including setup. Never add medians of separate components.

## Decisions

The primary test is the eight-tick first answer inside CPython 3.15 on the Mac. Seek a fivefold improvement over `ctypes` across the set on each pass and on at least 45 out of 54 programs individually on both. For one million ticks check whether the total falls by at least 20% on both passes. Also show where optimizing this part of the request makes little difference to the full command or loses to ordinary Python. Any results on another platform are separate replications.
