# Keeping just enough contenders for the first sixteen

One C implementation should be able to discard a losing primary key even when the caller knows nothing about how often that key occurs. It should also work when the caller can supply a column number instead of a Python key function. This experiment compares the two interfaces and asks whether branching on input length transfers to new applications.

## Two groups

1. **Familiar.** All 99 generators in the [two-key study](../ties/README.md) and their [specialists](../tie-specialists/README.md) are known. Take 4,096 rows from `make(n, 961007 + j)` for zero-based application number `j`, then ask for the first 16. This is a comparison on new inputs from known generators. Do not describe it as a holdout.
2. **Fresh.** Once the trial implementation, plan and controls are fixed, commission 15 new generators, one per domain below. Authors choose records, ordering, natural prefix length or full output, primary and secondary types, distribution and order of arrival. At least one key must be a simple tuple projection. No participant chooses algorithms using the new data or times. Run each generator at 64 and 4,096 records with seed `821090 + j` for zero-based position in this list. Use the same seed for both sizes. Use its own `limit(n)`. Keep both frequent and rare ties. These are independent synthetic examples with known constraints, no evidence about the frequency of these profiles elsewhere.

| Entry | Setting |
| --- | --- |
| DA | A tree nursery dispatching pots |
| DB | A music venue ordering stage-equipment cases |
| DC | A flower show arranging entries |
| DD | A large network of community book exchanges |
| DE | A telescope scheduling observations |
| DF | A sailmaker organizing rolls of canvas |
| DG | A walking club planning waypoints |
| DH | A restaurant coordinating courses between tables |
| DI | A furniture workshop matching drawer pulls |
| DJ | A warehouse of theater costumes |
| DK | A seed library filling requests |
| DL | A festival assigning light rigs |
| DM | A design studio reviewing font specimens |
| DN | A gemstone collection preparing exhibits |
| DO | A railway museum sorting spare parts |

Source files, module identities and schedules are frozen before any timings. Rebuild the extension and conduct failure and correctness checks first. If a code change is required after commissioning the fresh generators, document it before measuring and reassess which claims survive.

## What competes

All methods return the same references in a tuple, in stable ascending (primary, secondary) order up to the requested size. Inputs are plain tuple records. Key functions are pure, always return and produce one exact type per column from int, bytes and str. There is no storage across calls.

* **Pairs** sorts all rows with eager tuple keys. **Heap** uses `heapq.nsmallest` on those keys for a short request. **Buckets** groups rows in a Python dictionary and sorts relevant ties. They come from the [published controls](../ties/controls.py).
* **Chains** and **Radix** are the original two compiled implementations from the [preselected comparison](../native-ties/README.md). Both receive the original callbacks. **BySize** chooses Radix when the length is 64 and Chains otherwise, routing inside the timer. This checks the proposal in [review CY](../ties/updates/CY.json).
* **Frontier** uses the same two callbacks. On a short request, it maintains the smallest primary values and all additional rows tied at the cutoff. A key below the previous boundary can displace one entry. The other members of its old tie can be discarded only if the boundary falls. For longer requests the method orders the primary values in full.
* **Columns** runs the very same binary. Where a key function is exactly a bare return of a single constant nonnegative tuple index from its sole parameter, pass that index instead. Every other key keeps its original function. **Getters** supplies `operator.itemgetter` for the same fields to Chains. **Simple** uses the same getters with `heapq.nsmallest` or sorting, using one two-column getter if both are projections. These controls also get field information. The harness recognizes columns only in the study's own source to produce explicit declarations. The API performs no source inspection, profiling or training. As with writing literal arguments in the caller, this declaration is outside timing. Getters and Simple construct their own getters inside their timed functions.
* **Specialist** is the dedicated Python implementation for each of the 99 familiar applications. It can use additional facts about its own schema. There is no equivalent in the fresh group.

## Decisions fixed in advance

The primary target is **1.10× on each Python build for Columns relative to the strongest fixed general control on the 30 fresh jobs**. General controls are Pairs, Heap, Buckets, Chains, Radix, BySize, Getters and Simple. The strongest is the smallest sum of job medians, chosen separately on each build. Also compare Columns with Frontier to separate projection from the new algorithm. Report Frontier against Chains at the same callback interface, and compare Columns with the 99 Specialists separately. Show every individual result including regressions.

As a separate check, compare BySize with each of its two constituents on the new 30 jobs. It has to beat both in summed time on both builds to support the proposed length rule. The two job sizes are weighted equally by number of calls. The larger jobs can therefore dominate elapsed time. Break out each size. Do not adjust the rule after seeing any measurements.

## Timing

Lock output order and input fingerprints plus two balanced blocks per job. Shuffle the initial order once per job, execute every rotation, then every rotation of the reversed order. Each method appears twice in every timing position. Use the same schedule on CPython 3.13 and 3.15 on one Apple Silicon Mac. Run the fresh group first, then the familiar group, in separate benchmark processes for the two Python builds. No pilot calls in the timing processes. One invocation per duration. Leave ordinary garbage collection on. Do not remove slow rounds. An independent untimed run verifies callbacks and projected columns before measurement. Check identity, multiplicity, order and tuple type after every measured call.

Start the clock just before calling the selected function and stop on return. Include the method's own setup, ranking and building the output tuple. Exclude interpreter startup, loading the code, input preparation, establishing which column declarations the caller has supplied, answer verification and releasing the output. The interpreter and machine can warm up. All timing differences are observations on these jobs.

Use ratios of summed within-job median times, with baseline time divided by contender time. Above one favors the contender. Count wins and losses separately. This comparison cannot establish that any method speeds up arbitrary programs or that one hardware and runtime combination represents others.
