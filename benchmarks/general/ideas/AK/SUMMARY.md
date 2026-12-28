# Sharing a scan across overlapping range queries

An audio editor needs the peak amplitude and energy of 16 possible cuts. Each cut spans 512 samples and starts two samples after the previous one. Scanning each cut separately visits 8,192 samples. Together the cuts cover just 542 positions. Each request differs, so caching whole answers would yield no hits.

A sample contributes its absolute value and its square. To join two consecutive segments, take the larger peak and add the energies. With integer samples and exact arithmetic, regrouping these operations preserves both answers. That matters when the loudest sample leaves a window. The old peak alone cannot tell the editor which sample sets the next peak.

## Scanning from a shared pivot

Use the latest start as a pivot. In the example this is sample 30, counting from zero. Every cut includes it. Scan right from the pivot, saving the running summary in each request's slot as its end is reached. Then walk left from sample 29, prepending each sample to a second summary. At each earlier start, join that left summary to the right part already in the slot. Return all slots in request order, including duplicate replies.

Prepending matters when order affects the result. For jobs with release times on one machine, store the total duration and earliest finish from time zero. To append another sequence, add its duration to the first finish and take the later of that time and the second sequence's earliest finish. Swapping the sequences could change the answer. Both scans preserve operand order.

The method assumes a fixed queue of valid ranges on immutable snapshots with random access. Each operation must be pure and defined for every input. Joins must be exactly associative, and summaries must be immutable. The consumer sees only reply values in order and drains the queue. Empty ranges get a value chosen by the caller. Regrouping can change floating-point sums. Batching delays the first reply and can waste work if a consumer cancels.

## What sharing costs

The greedy method in `experiment.py` keeps adding consecutive requests up to a limit of 16. They must refer to the same snapshot object and share at least 32 records. It tracks the latest start and earliest end. The first rejected request starts the next batch. Singletons run directly. There is no warm-up or persistent index. Each shared batch uses insertion sort to order the endpoints for each pass. It needs at most 16 reply slots and 16 indices at once.

In the audio example, the direct loop made 8,176 joins across the 16 cuts. Sharing made 555 joins and visited 542 samples. All answers matched. The work model counted 491 planning and storage operations, including comparisons, shifted indices and reply handling. The avoided visits and joins must cover these costs. On eight disjoint requests, both methods visited 384 records and made 376 joins. Batching added eight initial checks and 28 admission tests.

Among valid partitions of the queue into consecutive batches, the greedy method uses at most twice the minimum number of record visits. Any eligible batch can share requests with at most two greedy batches. If it spanned three, the middle one could have taken at least one more request. Each greedy batch visits each covered record once. Its records are covered by the optimal batches that share its requests. Summing their sizes counts each optimal visit at most twice. The bound excludes sorting, storage and the cost of each callback.

## Testing other workloads

The offline version in `trial.py` sorts nonempty ranges by start before grouping and scans segments between requested endpoints. Three programs evaluate audio edits around transients, schedules around a long production job and monochrome brush strokes in drawing order. A fourth asks for waveform bins at several zoom levels. The bins line up with a competing index of fixed-size blocks. Different groups can revisit the same samples, and sorting the queue costs extra work.
