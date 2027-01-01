# Does a smaller first import pay for retrying a request?

The 0.3.0 binary includes a native compiler. Some calls can finish without loading it. A smaller front end can either finish them or restart the entire request in the complete engine. The question is whether the earlier answer on the first group pays for the extra setup and duplicated work on the second.

Use all 94 jobs from the [earlier mixed panel](../segments/PLAN.md) and all 132 from the [changing data panel](../patchwork/PLAN.md) on each pass. These are known synthetic workloads. No new holdout or representativeness claim. Keep the program, seed, data, expected answer, route and work numbers from each checked study. Count any changed result or refusal as a failed experiment. In a separate check remove the companion and verify which requests actually require it.

Compare the complete 0.3.0 ARM64 Mac module against a small module accompanied by a byte-identical complete one. Use a new interpreter for every request with the [same clock](../request.py). Measure import, call, their paired sum and whole process separately. Prepare source and input in memory before import. The outer clock also includes launch, reads, printing and exit. No cold filesystem claim.

Use three randomized blocks of the two methods per job with seed 764231. Reverse the job and observation orders on pass two and use the second input and scalar settings from both original studies. Divide sums of per-job medians for full by deferred. Keep every row. Show repeated wins, individual losses and the two panels separately. A general first-import improvement would need a ratio above 1.10 on both panels twice and no subgroup by language below 0.95 on either pass. Test the same criteria separately on process totals. A reduction in import alone does not qualify.

This study covers only the CPython module. It does not change the public command or any released wheel. It tests one ARM64 Mac. The split costs more storage. No claimed gain can transfer automatically to a different loader, a different operating system or an unrelated program.
