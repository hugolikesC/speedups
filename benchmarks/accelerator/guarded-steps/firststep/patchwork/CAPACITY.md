# What happens with room for more runs?

The [original disturbance study](DISTURBANCES.md) lost all region skips at 40 additional changes. On a separate Mac build changing only the region limit from 32 to 96, the same inputs retained 995,312 and 986,696 skipped updates out of a million. Each result agreed with the literal Python implementation and its separate control. This is follow-up work on a selected example. It establishes additional skips, with their elapsed-time value still unmeasured.

| Additional changes | Released 1 | Released 2 | Higher limit 1 | Higher limit 2 |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 999,852 | 999,852 | 999,852 | 999,852 |
| 1 | 999,836 | 999,836 | 999,836 | 999,836 |
| 4 | 996,996 | 999,788 | 996,996 | 999,788 |
| 8 | 997,108 | 999,728 | 997,108 | 999,728 |
| 16 | 995,872 | 996,144 | 995,872 | 996,144 |
| 24 | 990,244 | 989,908 | 990,244 | 989,908 |
| 28 | 990,388 | 987,492 | 990,388 | 987,492 |
| 32 | 109,320 | 708,228 | 994,992 | 988,444 |
| 40 | 0 | 0 | 995,312 | 986,696 |
| 48 | 0 | 0 | 979,396 | 995,744 |
| 64 | 0 | 0 | 751,408 | 826,244 |
| 80 | 0 | 0 | 617,140 | 977,952 |
| 96 | 0 | 0 | 114,428 | 31,208 |
| 112 | 0 | 0 | 0 | 0 |
| 128 | 0 | 0 | 0 | 0 |
| 256 | 0 | 0 | 0 | 0 |

The higher limit also changes the size at which the coarse screen runs. The [finder](pieces.rs) keeps the longest regions when it reaches the cap. Dropping an early region can create a gap the [executor](stitch.rs) will not cross, even when the remaining file is regular. More capacity helps some inputs but leaves the minimum region length, probe budget and gap checks in place. The larger build can spend extra time searching.

## Reproduce

Keep an unchanged checkout for the [checker](capacity.py). Use a separate full copy at [the baseline commit](https://github.com/hugolikesC/speedups/commit/3db25f7cac7eef54b1abbee3c0d1dcb0f05e5574). In the copy only, change `const LIMIT: usize = 32;` in `pieces.rs` to `const LIMIT: usize = 96;`. Build the experimental module with `python3 -IBS -bb build.py target local module` from that copy of the patchwork directory. Back in the unchanged directory, run `python3 -IBS -bb capacity.py /absolute/path/to/local verify`.

All counts come from the same two original fixtures. This change is experimental. The distributed 0.3.0 engine retains its 32-region limit.
