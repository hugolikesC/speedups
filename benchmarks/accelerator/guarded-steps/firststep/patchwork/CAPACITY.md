# What happens with room for more runs?

The [original disturbance study](DISTURBANCES.md) lost all region skips at 40 additional changes. On a separate Mac build changing only the region limit from 32 to 96, the same inputs retained 995,312 and 986,696 skipped updates out of a million. Each result agreed with the literal Python implementation and its separate control. This is follow-up work on a selected example. The additional skips helped at 40 changes, but their cost outweighed the benefit at 64, 80 and 96 on both turns.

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

## First import and answer

We separately timed both builds on this Mac with CPython 3.15.3. Each cell is the median of three fresh-interpreter measurements, in milliseconds, including import and first answer with input and source ready. The two turns reverse the order of jobs and methods. Each ratio divides 32-region time by 96-region time. A value above one favors the larger build.

| Added changes | 32 first | 96 first | 32 second | 96 second | Ratio 1 | Ratio 2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 1.03900 | 1.19121 | 1.05608 | 1.00371 | 0.8722× | 1.0522× |
| 1 | 1.06167 | 1.01733 | 1.04371 | 1.01208 | 1.0436× | 1.0312× |
| 4 | 1.67246 | 1.52700 | 1.02654 | 1.01087 | 1.0953× | 1.0155× |
| 8 | 1.92696 | 1.47354 | 1.06075 | 1.05775 | 1.3077× | 1.0028× |
| 16 | 1.53304 | 1.50054 | 1.41362 | 1.37138 | 1.0217× | 1.0308× |
| 24 | 2.19321 | 2.17417 | 2.33279 | 2.26987 | 1.0088× | 1.0277× |
| 28 | 2.14967 | 2.20183 | 2.51404 | 2.42912 | 0.9763× | 1.0350× |
| 32 | 2.76233 | 2.13963 | 3.28833 | 2.45463 | 1.2910× | 1.3396× |
| 40 | 3.20962 | 1.66229 | 2.97429 | 2.42313 | 1.9308× | 1.2275× |
| 48 | 2.93900 | 3.20825 | 3.11079 | 1.66042 | 0.9161× | 1.8735× |
| 64 | 3.25071 | 4.37287 | 3.07704 | 4.08392 | 0.7434× | 0.7535× |
| 80 | 3.20288 | 3.90833 | 3.19687 | 3.57058 | 0.8195× | 0.8953× |
| 96 | 2.94242 | 3.35425 | 3.16754 | 3.59046 | 0.8772× | 0.8822× |
| 112 | 3.13504 | 3.07775 | 3.09475 | 3.12150 | 1.0186× | 0.9914× |
| 128 | 3.67992 | 3.33204 | 3.26700 | 3.11542 | 1.1044× | 1.0487× |
| 256 | 3.52900 | 3.50892 | 3.33113 | 3.22421 | 1.0057× | 1.0332× |
| uniform | 3.32467 | 2.94904 | 2.97696 | 2.98821 | 1.1274× | 0.9962× |

At 40 additional changes the first answer improved by 1.93× and 1.23×. At 64 changes it took about a third longer on each turn, even though the new build skipped more than 750,000 ordinary updates. With very short regions, checking many candidates and paying for an unfinished tail can be expensive. The region count alone cannot select the fastest path. These 204 observations on one program are exploratory. They do not justify changing the default.

## Reproduce

Keep an unchanged checkout for the [checker](capacity.py). Use a separate full copy at [the baseline commit](https://github.com/hugolikesC/speedups/commit/3db25f7cac7eef54b1abbee3c0d1dcb0f05e5574). In the copy only, change `const LIMIT: usize = 32;` in `pieces.rs` to `const LIMIT: usize = 96;`. Build the experimental module with `python3 -IBS -bb build.py target local module` from that copy of the patchwork directory. Back in the unchanged directory, run `python3 -IBS -bb capacity.py /absolute/path/to/local verify`.

All counts come from the same two original fixtures. This change is experimental. The distributed 0.3.0 engine retains its 32-region limit.

Run `python3 -IBS -bb capacity_time.py verify` to reconstruct the timing table from the [204 observations](capacity-times.jsonl) and check both reference calculations. To gather new observations, run `python3 -IBS -bb capacity_time.py collect released-folder experimental-folder new.jsonl` with the two builds. The [measurement code](capacity_time.py) records separate import, call and whole-process clocks.

## Follow-up with a cost check

To limit losses at high fragmentation, a [second experiment](capacity.patch.txt) kept the 96-region search but declined some expensive attempts before the first proof. When there were more than 32 candidate regions, it counted uncovered bytes plus three copies of each pattern. It declined a gap over 8,192 bytes, a final tail over 2,048 bytes or an estimated cost over 16,384 byte updates. This estimate can only choose a path. It cannot establish correctness.

The original cutoff test expected 65 equal regions to lose over half the input to a 32-region cap. Raising the cap made that expectation fail. The experimental test now verifies all 65 regions survive, then checks the original cutoff and final long run at twice the new capacity plus one. All 42 Rust tests passed with this change. The retested module was byte-identical to the timed one.

Across all 17 comparisons the total ratios were 1.0417× and 0.9948×. Only 5 of 17 won on both turns.

| Changes | Released 1 | Trial 1 | Released 2 | Trial 2 | Ratio 1 | Ratio 2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 1.04892 | 1.08142 | 1.07304 | 1.08512 | 0.9699× | 0.9889× |
| 1 | 1.08896 | 1.02783 | 1.07146 | 1.13900 | 1.0595× | 0.9407× |
| 4 | 1.41883 | 1.30862 | 1.08787 | 1.05050 | 1.0842× | 1.0356× |
| 8 | 1.62517 | 1.87971 | 1.10596 | 1.10342 | 0.8646× | 1.0023× |
| 16 | 1.58342 | 1.76129 | 1.65667 | 1.57150 | 0.8990× | 1.0542× |
| 24 | 2.20029 | 2.18983 | 2.23133 | 2.15296 | 1.0048× | 1.0364× |
| 28 | 2.28917 | 2.21612 | 2.98817 | 3.65267 | 1.0330× | 0.8181× |
| 32 | 2.91096 | 1.67754 | 4.27729 | 3.04967 | 1.7353× | 1.4025× |
| 40 | 3.10025 | 1.63908 | 3.08767 | 2.65137 | 1.8915× | 1.1646× |
| 48 | 3.12617 | 3.14567 | 5.62496 | 6.37229 | 0.9938× | 0.8827× |
| 64 | 3.00308 | 2.94108 | 3.13275 | 3.16279 | 1.0211× | 0.9905× |
| 80 | 3.23858 | 3.13575 | 3.09829 | 3.03904 | 1.0328× | 1.0195× |
| 96 | 2.91342 | 3.11713 | 3.12517 | 3.24033 | 0.9346× | 0.9645× |
| 112 | 3.13625 | 2.91688 | 3.01538 | 3.03904 | 1.0752× | 0.9922× |
| 128 | 3.10825 | 3.12754 | 3.21008 | 3.17246 | 0.9938× | 1.0119× |
| 256 | 3.26608 | 4.16062 | 3.46437 | 3.47571 | 0.7850× | 0.9967× |
| uniform | 2.94150 | 2.99262 | 3.09571 | 3.63042 | 0.9829× | 0.8527× |

The units and order are the same as above. Every timed answer agreed with both reference calculations. At 64 changes the trial was within about 2% of the original module on both turns. The larger losses at other counts and inconsistent totals argue for keeping the released engine. This is a tuned follow-up using the same program and inputs, with a fresh baseline in each run. It cannot establish transfer.

The [204 measurements](policy-times.jsonl) are separate from the earlier 204. Run `python3 -IBS -bb policy.py verify` in the unchanged checkout. To rebuild the experiment, copy this directory's patch to a separate full checkout and apply it in that checkout's patchwork directory with `patch -p1 < capacity.patch.txt`. Build the module there and use the same collection command above with that variant as the second folder.
