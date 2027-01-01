# How easily does the strongest shortcut disappear?

The [cross-system comparison](OVERLAP.md) singled out N3 on P3 after measurement. This stress test deliberately revisits that pair. Flip the highest bit of one byte at the midpoint of each of several equal intervals across the million-byte input. The original disturbances remain part of the fixture. Check every answer against both Python implementations.

These are work counts on the two data turns, with the released FirstStep 0.3.0 Mac module. A skipped update still needs a byte check. Native counts the bytes left for the compiled tail. These counts do not measure elapsed time.

| Changed bytes | Skipped 1 | Skipped 2 | Native 1 | Native 2 | Regions 1 | Regions 2 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 999,852 | 999,852 | 0 | 0 | 5 | 5 |
| 1 | 999,836 | 999,836 | 0 | 0 | 6 | 6 |
| 4 | 996,996 | 999,788 | 0 | 0 | 8 | 9 |
| 8 | 997,108 | 999,728 | 0 | 0 | 12 | 13 |
| 16 | 995,872 | 996,144 | 0 | 0 | 20 | 19 |
| 24 | 990,244 | 989,908 | 0 | 0 | 27 | 27 |
| 28 | 990,388 | 987,492 | 0 | 0 | 31 | 31 |
| 32 | 109,320 | 708,228 | 890,626 | 280,426 | 4 | 24 |
| 40 | 0 | 0 | 999,872 | 999,872 | 0 | 0 |
| 48 | 0 | 0 | 999,872 | 999,872 | 0 | 0 |
| 64 | 0 | 0 | 999,872 | 999,872 | 0 | 0 |
| 80 | 0 | 0 | 999,872 | 999,872 | 0 | 0 |
| 96 | 0 | 0 | 999,872 | 999,872 | 0 | 0 |
| 112 | 0 | 0 | 999,872 | 999,872 | 0 | 0 |
| 128 | 0 | 0 | 999,872 | 999,872 | 0 | 0 |
| 256 | 0 | 0 | 999,872 | 999,872 | 0 | 0 |

At 28 added changes both turns still skipped over 98% of the updates. At 32 changes the two turns diverged. At 40 and every larger tested count neither skipped a region. The [scanner](pieces.rs) keeps at most 32 regions and imposes a minimum region size and minimum total coverage. The [executor](stitch.rs) also limits gaps and probe work. Change locations interact with the original disturbances, so this is not a general cutoff at 40 errors.

In a full checkout, run `python3 -IBS -bb disturbances.py verify /path/to/module-folder` with the [Mac build](USAGE.md) used for the [original results](RESULTS.md).
