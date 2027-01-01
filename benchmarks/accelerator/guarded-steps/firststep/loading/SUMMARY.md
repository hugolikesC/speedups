# The smaller import that lost on total time

Loading less code looks like a direct route to a faster first answer. FirstStep has a reader, an interpreter, several ways to prove that work can be skipped and a compiler for cases that still need native execution. If a proof succeeds, the compiler might never be used. Is it worth putting it behind a second load?

We tested that decision on one ARM64 Mac. The released 0.3.0 extension occupies 2,920,160 bytes. A new build kept the same checked reader, interpreter and proofs but left out the compiler. That brought the first file down to 569,056 bytes. An adjacent second file held a byte-for-byte copy of the complete module. This made it possible to measure startup with a smaller front end and still answer the hard cases. The pair required more storage than the original.

A request first goes to the small engine. If it can finish, the companion stays unloaded. On refusal the bridge locates the second file next to the original, loads the complete entry point and retries from the beginning. A failed proof never authorizes a guess. Genuine arithmetic errors still have to be handled. The cost of repeating work counts against the smaller build.

For a separate diagnostic we made a copy of the small module in a directory without its companion. The jobs that needed the second file then failed in a recognizable way. This tells us which calculations used the extra path. It does not give the timed code any information in advance. Every timed run had the companion available.

The comparison reused all 94 jobs from an earlier test of loops, byte scans and state updates and all 132 jobs from the study of changing byte patterns. The 226 cases included small inputs, million-unit calculations and some four-million-unit tests. The second pass changed inputs and scalar settings and reversed the order. Each job got three shuffled pairs in each pass. Every observation started in a new interpreter, giving 2,712 timings. We took the median per method for each job on each turn. The interpreter received no warmup request, stored answer or function compiled during an earlier operation.

The import improved on 209 of 226 jobs twice. On the first pass, mean import time fell from 0.873 to 0.735 milliseconds. The second pass showed much the same reduction. The trap was in the next interval. Mean time for the call after that import rose from 1.727 to 1.981 milliseconds on the first pass. Some calls now included a second load and a repeated calculation. The paired time for both parts is the number that matters to the caller.

The small engine sufficed twice for 163 jobs. Of those, 149 produced a first answer faster on both passes. Total speed ratios in that group were 1.131× and 1.118×. Another 60 jobs needed the second file twice. None of those jobs won twice. Their ratios were 0.881× and 0.888×. Three jobs changed groups between turns.

Across the whole set, first answers took 4.5% and 4.8% longer with deferred loading. Starting a process, reading inputs, collecting its output and waiting for exit gave nearly equal totals. The earlier mixed panel lost time on both passes. Even the panel with changing data gained only 2.6% and 0.7% in the speed ratio. Neither clock cleared the test criteria.

That result matters for a general accelerator. Counting wins gives every job one vote. Summing elapsed time lets expensive failures outweigh cheap successes. A system that chooses a path before seeing the result needs to earn its decision cost. Knowing afterward which cases needed the compiler is useful for diagnosis but cannot serve as an instant selector.

The complete module remains in the FirstStep release. A different split that can continue from a verified state without replaying the request is still an open possibility. These measurements apply to one implementation, known synthetic inputs and a single Mac.

[Detailed results](RESULTS.md) · [Measurement tables](TABLES.md) · [Reproduction](README.md) · [Plan](PLAN.md)
