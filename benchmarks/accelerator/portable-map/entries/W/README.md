# Mapping batches whose repetition changes

A delivery list can begin with individual destinations, then repeat a route
for several rounds and finish with new destinations. This mapper makes a
fresh decision for each block of up to 2,048 positions. It keeps no state
after the call.

Short inputs go directly through map. Before comparing or hashing any keys,
the mapper checks that every element has the same exact built-in integer,
string or bytes type. All other inputs go through map once in order. Each
map result must have the requested length because a callback raising
StopIteration can otherwise end iteration silently. A short result raises
RuntimeError.

## Choosing the work

An exact repeat of the preceding block can reuse its complete reply. For a
new block, the mapper samples up to 96 positions across the ends and middle.
Repeated sample values and existing dictionary entries suggest reuse. If
fewer than one in twelve sample positions could reuse a result, the mapper
usually evaluates directly. A narrow span of sampled integers also warrants
a closer look. A regular stride can miss a cycle of consecutive shelf numbers.

The sample never proves a result. For a possible constant block, the mapper
counts equal keys across the whole block. Otherwise the next occurrence of
the first key suggests a period. Equality of the two slices separated by
that period proves every later key repeats the corresponding earlier one.
The mapper can then evaluate one cycle and copy its reply, including a
partial final cycle.

For other repetitive blocks the mapper tries a bulk dictionary lookup.
On a miss, insertion order gives the missing keys in first occurrence order.
Computing their values and gathering by the original keys preserves duplicate
positions and accepts any result, including None and False.

## Costs and limits

The dictionary holds at most 2,048 keys and clears before an update would
exceed that bound. One previous block accounts for at most 2,048 more keys.
Temporary storage is bounded by block size apart from the output. With
ordinary hashing and bounded key costs, the work outside callbacks is linear
in the input length.

Type checks, sampling and slicing can outweigh cheap callbacks. A sample
can miss repeats, and a narrow sample can hide a long tail of unique keys.
A cycle with an early repeated key can miss the period check. Clearing the
dictionary can also discard useful results. These cases affect work only.
