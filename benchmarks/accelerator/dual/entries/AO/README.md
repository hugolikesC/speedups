# Reuse at either stage of an ordered map

Suppose a label printer receives N4/blue, H3/green and V2/blue. The first operation extracts a shade. The second prints its name in capitals. The complete answer is BLUE, GREEN, BLUE. The two blue orders have distinct identifiers, yet they can share the result of the second operation. An exact repeat of N4/blue can skip both operations.

## Two independent decisions

Short jobs use nested map calls directly. For longer jobs, each block of up to 1024 requests gets a fresh check for input repetition. The check looks for a familiar last key or duplicate keys in pairs sampled backwards from the end. A positive signal triggers a full type check of that block. A uniform block needs just one answer. Other candidates first try a dictionary gather, then compute missing keys in first-occurrence order and restore the original positions.

The second dictionary stores final answers by prepared value. Each hit resolves the current request and resets the miss count. After 24 consecutive misses, nested map handles up to 192 more requests without lookups. This limits the overhead of hashing when the final operation is cheap and values keep changing. Each bypass covers at most half the remaining work in the block, so the method checks again for repetition even near the end. A late change in the distribution can still go undetected during a bypass.

## Correctness and limits

Only exact integers, strings and bytes can serve as keys. Each dictionary handles one exact type at a time and clears on a type switch. Other values go through the relevant callback without equality tests or hashing. A callback result is never tested for truth. The only caught KeyError surrounds a lookup in the input dictionary with no callbacks. Each finish completes before the next prepare. A shortened map or a StopIteration from a direct callback raises RuntimeError.

The input dictionary keeps up to 3072 entries, leaving room for 1024 current keys. The prepared dictionary holds at most 4096. Both belong to one job. Temporary blocks and output assembly also use space. Sampling can miss repeats, collisions can make dictionary operations expensive, and cache resets can discard useful entries. Even a successful lookup may cost more than a trivial callback.
