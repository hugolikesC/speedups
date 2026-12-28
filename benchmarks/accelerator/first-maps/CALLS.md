# When did fewer conversions save elapsed time?

This follow-up counts calls after the [first-batch comparison](RESULTS.md). Its wrappers take no new timings. Each method must still return the same complete answers. The ratios come directly from the original uninstrumented recordings. The handwritten method is omitted because it can bypass the conversion function.

Avoided is the share of Direct calls that Map skipped. Fewer counts jobs with a strict reduction. Faster twice and Slower twice count those reduced jobs where Map took less or more time respectively than Direct on both builds. Remaining cases split or tied. Ratios divide summed Direct time by summed Map time over all jobs in the row.

| Group | Jobs | Direct calls | Keys calls | Map calls | Avoided | Fewer | Faster twice | Slower twice | 3.13 ratio | 3.15 ratio |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| All | 4752 | 10162944 | 5399460 | 6598944 | 35.07% | 1584 | 1078 | 481 | 1.3792 | 1.3735 |

## Length and traffic

| Length | Shape | Jobs | Direct calls | Keys calls | Map calls | Avoided | Fewer | Faster twice | Slower twice | 3.13 ratio | 3.15 ratio |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 16 | Repeat | 396 | 6336 | 396 | 6336 | 0.00% | 0 | 0 | 0 | 0.9544 | 0.9478 |
| 16 | Unique | 396 | 6336 | 6336 | 6336 | 0.00% | 0 | 0 | 0 | 0.9714 | 0.9649 |
| 16 | Change | 396 | 6336 | 3564 | 6336 | 0.00% | 0 | 0 | 0 | 0.9677 | 0.9659 |
| 16 | Reverse | 396 | 6336 | 3564 | 6336 | 0.00% | 0 | 0 | 0 | 0.9627 | 0.9699 |
| 256 | Repeat | 396 | 101376 | 6336 | 6336 | 93.75% | 396 | 294 | 97 | 4.6614 | 4.4205 |
| 256 | Unique | 396 | 101376 | 101376 | 101376 | 0.00% | 0 | 0 | 0 | 0.9752 | 0.9801 |
| 256 | Change | 396 | 101376 | 53856 | 53856 | 46.88% | 396 | 245 | 137 | 1.4535 | 1.4537 |
| 256 | Reverse | 396 | 101376 | 53856 | 101376 | 0.00% | 0 | 0 | 0 | 0.9775 | 0.9766 |
| 6144 | Repeat | 396 | 2433024 | 152064 | 152064 | 93.75% | 396 | 303 | 92 | 5.4390 | 5.2090 |
| 6144 | Unique | 396 | 2433024 | 2433024 | 2433024 | 0.00% | 0 | 0 | 0 | 0.9925 | 0.9978 |
| 6144 | Change | 396 | 2433024 | 1292544 | 1292544 | 46.88% | 396 | 236 | 155 | 1.4332 | 1.4114 |
| 6144 | Reverse | 396 | 2433024 | 1292544 | 2433024 | 0.00% | 0 | 0 | 0 | 0.9931 | 0.9939 |

## Conversion counts relative to the controls

The last group can overlap the preceding two.

| Comparison | Jobs | Direct calls | Keys calls | Map calls | Avoided | Fewer | Faster twice | Slower twice | 3.13 ratio | 3.15 ratio |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Same calls as Direct | 3168 | 5094144 | 3894660 | 5094144 | 0.00% | 0 | 0 | 0 | 0.9920 | 0.9949 |
| Fewer calls than Direct | 1584 | 5068800 | 1504800 | 1504800 | 70.31% | 1584 | 1078 | 481 | 2.2686 | 2.2229 |
| More calls than Keys | 1980 | 2553408 | 1353924 | 2553408 | 0.00% | 0 | 0 | 0 | 0.9922 | 0.9929 |

## Reproduction

From this directory run `python3 -I -B -S calls.py --check CALLS.md` to check the original pair, count record and report. The checker reconstructs input equality from the generator's index sequences. Use `python3 -I -B -S calls.py --replay` to rerun the trusted applications with counted callbacks, or `--jobs CODE` to show one slot's data.

For a new recording, first complete both measurements and the [ordinary checks](README.md). In a copy with unused output paths run `python3 -I -B -S calls.py --record` to write `calls.json`, then `python3 -I -B -S calls.py --out CALLS.md`. The diagnostic has its own source digest and does not change the registered experiment.
