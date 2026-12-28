# Sparse and fully occupied native query caches

See the [CPython 3.13 tables](PY313.md) and [CPython 3.15 tables](PY315.md) for all 216 measurements. Each cell is one allocation trace. These are live bytes tracked by CPython after the first answer tuple was discarded. They exclude the original inputs, the interpreter and the libraries.

| Possible questions | Inputs | Roots | Questions reached | Masked bytes, 3.13 | D bytes, 3.13 | Masked bytes, 3.15 | D bytes, 3.15 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 65,536 | 16,384 | 32 | 128 | 10,625,432 | 164,760 | 10,625,728 | 165,056 |
| 8,192 | 4,096 | 32 | 128 | 1,352,088 | 66,456 | 1,352,384 | 66,752 |
| 8,192 | 4,096 | 2,048 | 8,192 | 1,352,088 | 1,346,064 | 1,352,384 | 1,346,360 |

Here each answer reuses an input integer. The largest sparse case saved 98.45% of the traced bytes on 3.13. The ratio was 64.49 to one. With computed replies in the same case, Masked retained 10,629,528 bytes and D retained 168,856. D allocates cells when a question is reached, so its storage also depends on how many different questions have ever been visited since the last clear. In the last row all cells were used and the difference fell below half a percent. With only 64 inputs and all 8,192 questions reached, the block headers made D slightly larger on both versions.

An allocation request can reserve address space before the OS assigns physical pages. These ratios cannot establish an equivalent reduction in process memory, cost or time. [The plan](PLAN.md) explains that limitation and the release checks. [Rebuild or verify](README.md) the [3.13 record](py313.json) and [3.15 record](py315.json) independently.
