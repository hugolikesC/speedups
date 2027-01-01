# FirstStep with longer exact advances

[Install FirstStep 0.2.0](USAGE.md) · [First-use results](RESULTS.md) · [Short report](SUMMARY.md) · [Verify the tables](audit.py)

The [previous engine](../skips/README.md) often spent most of a calculation on the part left after its short search. This experiment changes how that remaining work is handled. It uses the same CPython functions and [combined command syntax](../skips/README.md). All analysis is local to one request.

## What is new

1. **Changing divisors.** [The sum routine](floors.rs) accepts affine numerators and changing affine denominators of fixed nonzero sign in a restricted straight-line program. On a run with a fixed floor quotient, the remainders form an arithmetic progression. Two inequalities determine the length of that run. A logarithmic count of the number of runs can suppress expensive attempts. The caller checks the extremes of any signed total, including the prefix where a quotient changes sign.
2. **Wrap events.** [A separate rule](wraps.rs) recognizes a striding value reduced by a positive growing modulus. It proves how long both bounds on the unreduced value hold, advances across that stretch and checks the next wrap explicitly. An overflowing numerator cannot be rescued by its small remainder.
3. **Entry bounds.** [An interval analysis](invariants.rs) begins with the actual state. It must contain that state and enclose every successful next state before the compiler uses it. A local arithmetic check is removed only if that specific operation is proved safe. A byte is always a separate read-only input in the range 0 through 255. Failure to prove a narrow range leaves the original checks in place.
4. **Long cycles.** [The native driver](kernel.rs) can advance the current state by one or many ticks. It reuses the previous proof that selected totals cannot affect control. While looking for a longer repeat it retains an anchor, the current state and two extrema per independent counter. It checks the extreme values translated to the last future full copy. Earlier copies lie between two checked endpoints. It executes the remaining partial cycle normally. The memory needed for this second search is independent of the period.
5. **Equivalent gaps.** [A byte table](gaps.rs) can have many labels with identical effects in every row even though the common effect varies between rows. We check all labels and all rows. Between rare events the common transition follows a deterministic path on at most eight rows. Count its prefix and complete cycles, then its remaining edges. Reconstructed visits preserve totals and final state, and need not preserve each label's frequency.

The fixed-state scan also allows more time for a guard to settle when it is active throughout a short prefix. The full 256-successor check is unchanged. An unsuccessful probe resumes the exact remaining work. Search limits, estimates and samples can only influence which proof or fallback is tried.

## Build and test

Use a full checkout with standard GIL-enabled CPython 3.10 or later, its headers, a C compiler and Rust supporting the locked dependencies. Start in this directory with empty output paths. The [recipe](build.py) reuses earlier source files and temporary copies of the drivers. It does not edit a published engine.

~~~sh
python3 -IBS -bb build.py target local test
./local/tests
python3 -IBS -bb build.py --existing target local module
python3 -IBS -bb build.py --existing target local command
python3 -IBS -bb check.py local --command local/firststep
~~~

The [checks](check.py) replay both sets of earlier answers. Additional cases exercise positive and negative divisors, interval bounds, overlapping phases, changes in byte density, partial periods, a division by zero after a warm-up and a counter which overflows inside the final period despite a representable final value.

## Run the combined command

~~~sh
./local/firststep --report range ../skips/unseen/l2.py solve 34155968 1000000
./local/firststep --report range ../skips/unseen/l3.py solve 34155969 1000000
./local/firststep --report range ../skips/unseen/l4.py solve 34155970 1000000
~~~

The answers are `(17863, 79, 96)`, `491098104` and `160415`. Each report starts with one route number and the same five counts as [the earlier engine](../skips/README.md). The first four counts sum to the number of requested units. Routes 4 and 5 include moving-divisor sums. Routes 42 and 43 are a rule and range respectively with a cycle found by the native search, with the skipped length in the third count and all native work in the fourth. Routes 44 and 45 are the wrap shortcut, with all ticks in the second count and one successful proof. Byte routes 51 through 58 indicate a table with equivalent gaps. The second count includes all bytes handled by that table.

The Python interface remains `firststep.run`, `firststep.report`, `firststep.step` and `firststep.step_report`. Keep earlier builds in separate folders. Use only trusted, valid isolated programs and the signed 64-bit subset described in the [original contract](../README.md). No Python source is imported by the native engines. The verification harness executes trusted reference functions. The [plan](PLAN.md) describes the reserved programs, controls and timing boundaries.
