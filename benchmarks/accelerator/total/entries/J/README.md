# Caching repeated finish arguments

Short batches use a direct nested map. Otherwise the selector samples both ends and regularly spaced positions in the middle. Repeated raw keys can trigger grouping in insertion order. A final dictionary lookup restores every position.

Pure, total callbacks let preparation finish before rendering starts. A second sample checks the actual prepared values. A uniform sequence needs one evaluation after a full equality check. For likely repeats, small groups use a dictionary and larger groups use a fresh `functools.cache` on a local forwarding function. Each stage has its own homogeneous key type. Final answers never serve as keys.

An expensive finish shared by many records can justify caching. Cheap distinct conversions pay for an intermediate tuple and sampling. If every sampled value differs but all unsampled records share one code, the selector misses almost all potential savings.
