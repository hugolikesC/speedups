# A heading index from launch to exit

**Native missed at least one of the four required comparisons on the extracted folder.**

This is a standalone Python job on a clean [Speedups Galaxy vault](https://github.com/hugolikesC/speedups/releases/tag/galaxy-v1.0.0). The measurements cover launching the interpreter, importing the code, reading the requested files, creating the index, writing every result and exiting. They do not measure Obsidian. All methods use installed files and can benefit from operating system caches. A download, installation or local build is extra.

## Tasks

| Task | Markdown files | UTF-8 input bytes | Headings | JSON bytes |
| --- | ---: | ---: | ---: | ---: |
| Folder | 500 | 1,926,153 | 1,906 | 103,220 |
| Zip | 500 | 1,926,153 | 1,906 | 103,220 |
| Home | 1 | 1,720 | 2 | 78 |

Folder discovers and reads the extracted files. Zip works from the compressed archive directly. Both return the same ordered bytes. Home reads only the extracted starting note. All three import JSON support, which also loads the regular expression library used by Reference.

## Measured waits

Times are median milliseconds with minimum and maximum in parentheses. The ratios divide the control time by Native time within each of 12 rounds, then take the median. Above one favors Native. The paired median can differ from a ratio of medians. W/T/L counts faster, equal and slower Native results. A dash marks an incomplete arm.

### CPython 3.13.18

| Task | Control | Control ms | Native ms | Paired median | Ratio range | Native W/T/L |
| --- | --- | --- | --- | --- | --- | --- |
| Folder | Reference | 59.552 (55.287–109.073) | 64.791 (54.976–97.589) | 0.97072 | 0.75786–1.63126 | 3/0/9 |
| Folder | DL | 62.692 (55.442–77.457) | 64.791 (54.976–97.589) | 1.00447 | 0.79370–1.11006 | 6/0/6 |
| Zip | Reference | 65.363 (59.856–77.193) | 64.817 (56.870–75.355) | 1.03890 | 0.87228–1.16015 | 8/0/4 |
| Zip | DL | 66.008 (57.337–73.648) | 64.817 (56.870–75.355) | 0.99839 | 0.89330–1.13618 | 6/0/6 |
| Home | Reference | 42.714 (36.334–57.424) | 42.936 (36.304–49.945) | 0.98658 | 0.89991–1.48348 | 4/0/8 |
| Home | DL | 41.495 (36.539–47.431) | 42.936 (36.304–49.945) | 0.98114 | 0.75173–1.06345 | 5/0/7 |

### CPython 3.15.3

| Task | Control | Control ms | Native ms | Paired median | Ratio range | Native W/T/L |
| --- | --- | --- | --- | --- | --- | --- |
| Folder | Reference | 62.709 (56.006–71.668) | 62.134 (52.502–78.545) | 1.02332 | 0.82194–1.10021 | 9/0/3 |
| Folder | DL | 62.574 (55.461–68.905) | 62.134 (52.502–78.545) | 0.99128 | 0.84398–1.09450 | 6/0/6 |
| Zip | Reference | 67.710 (62.968–84.519) | 66.965 (63.985–75.838) | 1.03301 | 0.91630–1.22969 | 9/0/3 |
| Zip | DL | 69.148 (60.987–80.759) | 66.965 (63.985–75.838) | 1.02706 | 0.95315–1.14320 | 9/0/3 |
| Home | Reference | 40.661 (35.026–48.133) | 41.431 (34.977–46.194) | 1.00867 | 0.90516–1.05816 | 7/0/5 |
| Home | DL | 40.794 (34.853–46.488) | 41.431 (34.977–46.194) | 0.99886 | 0.85828–1.11147 | 6/0/6 |

## Checks and limits

All 216 launches returned the exact expected output bytes.

The [plan](PLAN.md) fixes the primary test at four Folder medians strictly above one. The other tasks are secondary. A fixed set of files on one arm64 Mac cannot predict results on unrelated collections. See the [replay instructions](README.md) and [separate in-memory scan](../native-headings/RESULTS.md).
