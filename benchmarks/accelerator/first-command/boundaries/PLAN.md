# Choose arithmetic for a standalone first answer

These are two separate comparisons. One totals a [grid with linear constraints](../../grid-totals/RESULTS.md). The other selects a charge by [comparing two rounded schedules](../../lattice-sums/RESULTS.md). Both operations can use [the same fourth-degree calculation](../../lattice-sums/quartic/native/PLAN.md). Choose that routine using the stated initial inputs before timing these candidates.

## Controls

- Check 24 Go methods for each operation. Give them the same fourth-degree callback. Each method has to work on the entire bounded input family. It must not modify the request or share an answer across calls. Reject an incorrect integer, a panic, a changed input or a call outside the callback's range.
- Reuse all 2,452 checked grids and 14,148 paired-schedule examples from the public functions. Check the 144 timing inputs per operation before timing too. Record exclusions with the first failure. These checks use small loops, independent arithmetic, edge identities and application examples.
- Match the sizes and inputs in the original [grid study](../../grid-totals/PLAN.md) and [schedule study](../../lattice-sums/APPLICATIONS.md). Use seven randomized blocks per input. Start a second pass with job and method orders reversed. Limit the Go scheduler to one logical processor. Include the entire method call and all its preparation. Do not include generating inputs, startup, decoding or verification. Compare each integer after stopping the clock.
- Select the lowest sum of 72 per-input medians in the first pass on the initial applications. Break ties by the documented method order. Apply that choice to both passes of 72 further inputs. Compare it with the next initial candidate and report the range across methods.
- This step selects a general routine per operation. It cannot support a claim about a new program launch. Benchmark a complete command separately, including JSON, launch and receipt of the answer.
