# Can a general method win on its first job?

## Question

A caller already has ordinary deterministic Python callbacks and a valid immutable input. Can one method beat a direct application of those callbacks while paying for all decisions, state and output on its very first call? The primary confirmation comparison is the **first development pick against Direct on a single frame**, ordinary and adverse separately on each interpreter. Its comparisons against stronger methods, whole jobs, and the remaining finalists are also reported. A first frame here is a complete one-frame request. Whole jobs are separate inputs. Their first responses are not timed separately.

This study measures calls from a running interpreter. Interpreter launch, importing code, preparing input and validating answers are outside this clock. No machine-specific profile, setup operation, trial call, calibration or state from any prior job is available to the algorithms. Module and callback definitions may contain constants independent of inputs. Candidates must conform to the [contract](CONTRACT.md) and cannot move job work into imports. This is an experiment on trusted functions, separate from performance of the installed package and from process startup.

## Registration

Use permanent candidate slots A through CU in spreadsheet order. Use the 99 previously published [applications](../README.md) as a separate list with the same labels. A candidate is evaluated across applications. No letter indicates a selected pairing. Prior studies disclosed the applications and their behavior. The split below tests a choice on other applications from those families, with fresh seeds. It cannot establish transfer to unrelated software.

Publish this plan before opening submitted algorithms for comparison. Before timing, lock the plan, contract, harness, all original workload hashes, original oracle and control sources, candidate source hashes, missing slots and public review exclusions. Permit exclusions for untrusted or nonconforming code with a recorded reason. Never load a rejected entry. No replacement or modification after freezing. The first stage admits each remaining implementation on each build using small disjoint probes. They cover empty jobs and batches, conditional fields, replacements, ties, repeated requests, changed lengths, negative values, integers larger than a machine word, and ranking with either arity. Every measured call gets fresh code independently of these probes.

## Fixed split and inputs

Sort the application labels within each original family by SHA-256 of ASCII `first-v1/split/CODE`, then by spreadsheet slot. The first eight in each family form the 24 development applications. The remaining 25 per family form 75 confirmation applications. Use spreadsheet order within each stage. One set contains these four cells in order.

| Traffic | Request | Development seed |
| --- | --- | ---: |
| ordinary | first frame | 63061759 |
| adverse | first frame | 120112169 |
| ordinary | whole job | 210582029 |
| adverse | whole job | 375617021 |

Use the same cell seed for each application. Generate and check its complete original payload. For a first frame retain the initial state and exactly the first frame, including its changes. Take the corresponding prefix of the complete independent oracle reply. Within an application flag any exact duplicate payload and omit its later occurrence from all comparisons without remeasuring it. Commit the application, seed, cell, input and answer fingerprints, dimensions and actual execution order in the record.

Finish both development builds and publish the fixed selection including both record digests before generating confirmation inputs. Three new sets of four seeds use the SHA-256 of ASCII `first-v1/seeds/DIGEST/COUNTER`, with DIGEST the lower-case hex SHA-256 of the canonical selection record body before adding seeds. Start COUNTER at decimal 0 and increment it on every attempt. Interpret the hash as a big-endian unsigned integer, reduce modulo 1,000,000,000 and add 1,000,000,000. Skip repeated values. Consume the seeds in set and cell order above.

## Timing and checks

Use the same arm64 Mac with standard GIL CPython 3.13 and 3.15, enabled automatic GC, hash seed 280173, no optimization flags and one project timing process at a time. Test four controls on every job.

* [Direct](../controls.py) applies both stages to every requested position with nested maps.
* Frame groups equal item keys in each frame, computes each key once and expands the replies.
* Across reuses outcomes and postprocessing within the job. For watched fields it subscribes cached results to the fields actually read and invalidates on effective replacements.
* Special uses the application's handwritten implementation. It can exploit domain knowledge. It receives the same valid input as the generic methods.

For each job include all controls and all admitted methods for this stage. Sort method names by digest under a fixed schedule keyed by job and method, reversing the order for 3.15. Each method appears once. Each invocation begins with a new workload namespace and new function code objects including the solver. Recreate these from trusted source before timing, using only local compilation or serialization of that compilation. Standard library modules and interpreter internals may be shared. Bind only code, k and the application family, without providing the job. Recreate the caller's tuple containers and collect generation zero before each call.

Measure one call in wall nanoseconds using `perf_counter_ns`. Include dispatch, initialization, deciding how to run, all state updates, scoring, ranking, building every answer and synchronous cleanup before return. Hold the complete result through the stop reading. No warm-up, repeated timing of an input, outlier filtering or overhead subtraction. Deferred cycle collection may occur outside the call. Check the full type-sensitive answer and unchanged input after every call against the [oracle](../oracle.py), which uses a separate copy of the workload code, recomputes every position, validates reads and fully sorts rankings. Store every valid duration. Wrong answers and exceptions are visible failures. A broken generator or oracle invalidates the run.

## Fixed decision

Drop a job from paired statistics on both builds if any of its four controls fails on either. Retain every such failure by job, method and build. A candidate with any probe or measured failure on either build is ineligible for that stage. Report all permanent development slots and all finalist outcomes. Stop selection if any family or cell is empty or no candidate qualifies.

For each retained job on each build let G be the fastest of Direct, Frame and Across. Use G divided by candidate time. Each job counts equally. Rank by the larger of the competing candidates' **weaker-build geometric means** over all development jobs. Compute the ordering exactly using products of rational numbers. Break ties by higher worst individual ratio across both builds, then earlier spreadsheet slot. Select the top three overall, then the leader within each of PLAIN, WATCH and RANK using the same rule on that family. Remove duplicates preserving order, then fill in overall order to six or all qualifiers if fewer. Never reseat the first pick after inspecting confirmation.

## Reporting and scope

Show eligibility, geometric means, ratios of summed elapsed times, strictly faster counts, ties, losses and worst individual ratios. For confirmation report each finalist against Direct, G, Special and the fastest of all four, with breakdowns by build, cell and family. Keep the job details and failure register. The fastest control varies per job and is an after-the-fact comparison. Single-call times can be noisy. Cells, repeated seeds, applications and Python versions can be correlated. A gain on one host does not imply a guaranteed first-call win. Verification checks source identities and recording consistency. Replay runs fresh calls and checks every answer without verifying physical elapsed times.
