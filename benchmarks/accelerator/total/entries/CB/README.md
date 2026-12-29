# Finding long cycles at block boundaries

For large batches, block width w is the square root of the size rounded
down. Each stage samples both end blocks and every wth interior key.
The second stage shifts interior samples by half a block. Every lag p
is represented. The first sampled index j at or beyond p has j minus p
in the first block. This detects even long periods.

Distinct samples use direct mapping. If the distinct count is at most
a quarter of sample size, a trial lookup uses sampled keys. A miss adds
only missing keys. Otherwise the stage counts all keys and groups if
at least one eighth of positions repeat. Lookups restore order.

Sampling can miss concentrated repeats. In a 4,096-item batch, suppose
the end blocks and zero-based indices divisible by 32 all have distinct
keys. One other key fills every remaining position. With identity
preparation, both stages miss that reuse.
