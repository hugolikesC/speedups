# Choosing where to reuse a two-stage calculation

A store assigns five slots to each numbered rack. For the box label `P07A`, preparation extracts rack 7 and the second stage computes slot `5 * 7 + 2`, giving 37. A repeat of `P07A` can reuse both steps. The distinct label `P07C` can still share the second step.

Jobs shorter than 64 items run directly. Longer jobs use independent blocks of up to 1024 positions. A small sample of adjacent and spaced inputs checks for repetition without calling either function. When at least a quarter of an eligible sample repeats, the block uses input keys. A constant sample requires a full check before one answer can fill the block. If the sample is mixed or shows little repetition, preparation supplies each key as its turn arrives.

The first run of equal keys needs just one saved answer. A second distinct key starts a dictionary mapping keys to earlier output positions. This allows any output, including `None` and `False`. A lookup miss cannot hide a callback error. The table holds at most 128 keys. On a miss beyond that capacity the rest of the block runs directly. A table of prepared values can retire earlier if fewer than a fifth of previous positions were hits. This check starts after 8 to 64 distinct keys, depending on block length. A new block starts fresh.

The sample and the chosen keys are each checked for a single exact type, either int, str or bytes, before hashing or comparison. A change in the chosen key type ends reuse for that block. Dictionary equality distinguishes different integers with the same hash. Each answer is resolved before the next preparation. A short map result signals callback exhaustion and becomes a runtime error, as does a directly raised StopIteration.

Block slices and sample storage are bounded. The output list and returned tuple can coexist briefly. Sampling can miss long cycles or overstate repetition. A burst after retirement can miss reuse until the next block. Even a correct prediction can lose when checking a key costs more than a cheap finish.
