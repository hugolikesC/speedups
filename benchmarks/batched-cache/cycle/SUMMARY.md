# Before changing the algorithm, check the seventeenth key

Imagine repeatedly opening a page with seventeen small documents. A cache has room for sixteen. Every pass requests the same documents in order. Just before the next pass, the cache holds documents two through seventeen. Opening document one forces out document two. Opening document two forces out document three. The page can run forever without a single cache hit.

We tested this pattern on [4,112 requests](RESULTS.md). Each request parsed a JSON document of 24 records and added up their amounts. On Python 3.15, ordinary uncached calls took 16.11 ms. Python's built-in least recently used cache with sixteen entries took 16.42 ms. With seventeen entries the same library took just 0.20 ms.

The difference is about 82 times. It comes from crossing a particular capacity threshold in a deliberately unfavorable pattern. A real workload can have a changing set of popular requests. If memory permits, it is worth measuring several nearby capacities before implementing a new policy.

The benchmark starts with the IDs and documents in memory. It does not count network requests or infer a disk speed. The [trial records](README.md) include two warmups, fourteen measured calls per method and a separate pass for counting work and checking each answer.

## If the cache cannot retain an extra answer

The caller here has a complete list and wants all answers in order. It can send groups of up to 64 requests. The [packaged mapper](../../../docs/batched.md) keeps every answer needed within a group, then throws away all but the sixteen most recent distinct entries. The next group starts with precisely the contents ordinary eviction would have left. The temporary dictionary can still hold seventeen distinct answers.

Putting the short group of sixteen first, then submitting 64 groups of 64, required just 80 evaluations. The run took 0.76 ms including setup, slicing, lookup, evaluation and assembling a single output list. That is 21.7 times as fast as the sixteen-entry library cache. The same comparison gave 18.3 on Python 3.10 and 21.2 on Python 3.13.

## How much came from planning?

A [separate calculation](../Q/README.md) finds the best grouping of consecutive requests under this size limit. It proves 80 evaluations is the minimum, compared with 4,112 when each request has to stand alone. But running this optimizer and executing its plan took 40.70 ms. The savings in evaluator calls did not cover planning.

There is a much cheaper way to get close. Fill each group from the beginning and let the last one be short. It took 81 evaluations and 0.77 ms. Compared with the optimal grouping, that is a single extra evaluation. Almost all the opportunity came from being allowed to group the requests at all.

We also [held the mapper fixed](WIDTH.md). The same library function ran in 21.42 ms on singleton groups and 0.75 ms on groups of up to 64. With the whole list in one group it ran in 0.40 ms. Even then the ordinary seventeen-entry cache was faster at 0.20 ms. This comparison includes the cost of creating and joining every group.

## Where the gain disappears

Replacing each JSON computation with a table lookup gives identical answers. Now directly looking up all 4,112 results took 0.083 ms. The short-first grouping took 0.424 ms. Even avoiding almost every evaluator call could not pay for maintaining the dictionaries and slicing the list.

With only sixteen distinct JSON documents the sixteen-slot cache already fits the working set and wins against grouping. At 33 distinct documents the grouped method still wins by a factor of 3.35 against that cache. With 4,112 distinct documents there is no reuse, and the method loses again. These four points illustrate how sensitive a speed comparison is to request order, repetition and cost.

The caller has to be able to wait for a group. A program that owes one answer before it can learn the next request cannot count future requests as free information.
