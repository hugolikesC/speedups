# Reuse a repeating input cycle or a shared intermediate value

Suppose a workshop orders shelf boards in 10 cm increments. Measurements of 101, 184 and 200 mm all round up to two increments. The first stage still processes each different measurement. The second stage can format the label `20 cm` once. If a whole sequence of measurements repeats, both steps can be skipped for the repeated positions.

## Discovering cycles

The map considers up to 1,024 positions at a time. Each group gets a fresh decision, so a long stretch of unique inputs can give way to reuse later. Short jobs of fewer than eight positions call both functions directly.

When there is no active cycle and a group has at least 64 positions, a sample includes both ends and every eighth position in the middle. In an exact cycle of length at most half the group, some position among the first eight repeats at a sampled multiple of eight. If the sample has no duplicates, the map can skip searching for an input cycle. It can still reuse intermediate results.

An eligible constant group of at least eight positions needs at most one calculation. Otherwise the first recurrence of the leading value can suggest a period. Matching the two overlapping slices one period apart proves the repetition, including a partial final cycle. The map rotates the prefix and its answers by the leftover length so the next group can continue at the correct position. It verifies the new group before replaying any answer. A repeated leading value inside a cycle can hide the true period. For irregular repeats, a dictionary in first occurrence order also allows expansion when at least a quarter of positions are duplicates.

## Preserving the two stages

Only exact integers, strings and bytes qualify for reuse. Each sample or group used for input comparisons must first pass a type identity check. Mixed groups can go straight to individual calls. Each prepared value is resolved through the second stage before the next prepare begins. A consecutive equal value of the same eligible type can reuse the previous answer. Separate dictionaries for the three types prevent cross-type comparisons. Other values pass directly to the callback. No test of the final answer is needed, so false values and opaque objects work too.

The intermediate dictionaries share a limit of 4,096 keys and clear together on the next miss at capacity. Input dictionaries, rotation data and temporary answers are bounded by the group size. The output grows with the job. Cheap callbacks, mostly distinct values, hash collisions and repeats just beyond the retention limit can make the checks costly. No table persists into another job.
