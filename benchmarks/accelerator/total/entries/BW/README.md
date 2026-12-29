# Sample each stage separately

Up to eight blocks share two dictionaries. Spaced raw keys and a prefix
of actual prepared keys update separate sets. Set growth reveals repeats
within and across samples. With little evidence of repetition, remaining
records flow through nested maps. Unique records can still share finishing
work when their prepared keys coincide.

At a promising stage, the mapper tries to copy cached answers in order.
A miss discards the partial copy before any new callbacks. The mapper then
computes missing distinct keys once and gathers answers in order. Equal
keys give interchangeable results. Total callbacks permit early preparation
of a prefix. Auxiliary space is linear and local to the call.

For 4,096 distinct records, suppose each 512-record block starts with 64
unique prepared keys and every other position yields the same key. The
samples miss all repetitions. The mapper calls finish 3,584 times for that
key alone.
