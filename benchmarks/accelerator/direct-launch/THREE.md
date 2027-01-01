# Should a Python caller start the FirstStep command at all?

**Use the module when a trusted calculation can share the caller's process.** With all reads charged and the launcher or module still to import, the direct module took about one eighth of the time of even the smaller native launcher on these four jobs. The benefit shrank to 1.23× and 1.26× when the clock included starting and collecting the Python parent too.

This is an exploratory follow-up on the four FirstStep jobs from the [24-command comparison](RESULTS.md). All three paths start inside a fresh parent interpreter. They use the same source files, paths, data and expected output. No timed path receives the bytes in memory. The driver checks every returned byte against the original recorded outputs.

- **Standard** imports `subprocess` and starts the released command with captured streams.
- **Direct** imports the [native launcher](README.md) and starts the same executable.
- **Module** imports [FirstStep 0.3.0](../guarded-steps/firststep/patchwork/USAGE.md), reads the source and any input file, converts the arguments and evaluates the program inside the parent. It also produces the same answer text.

Each job used five shuffled blocks of all three methods. Turn two changed input sizes and reversed the order. The 120 observations used CPython 3.15.3 on one ARM64 Mac. Times are medians in milliseconds. All four sums the four individual medians. Request begins before importing the chosen tool. Parent includes launching Python, reporting the result and exiting. Ratios above one favor the module.

| Clock | Turn | Job | Standard | Direct | Module | Standard / module | Direct / module |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| Request | 1 | fs-changes | 28.42104 | 9.77754 | 1.49042 | 19.0692× | 6.5603× |
| Request | 1 | fs-marks | 26.24583 | 10.54971 | 1.78188 | 14.7293× | 5.9206× |
| Request | 1 | fs-range | 19.98942 | 11.78012 | 1.16721 | 17.1258× | 10.0926× |
| Request | 1 | fs-step | 18.81046 | 9.65113 | 0.98450 | 19.1066× | 9.8031× |
| Request | 1 | All four | 93.46675 | 41.75850 | 5.42400 | 17.2321× | 7.6988× |
| Request | 2 | fs-changes | 17.79087 | 8.91258 | 1.14304 | 15.5645× | 7.7972× |
| Request | 2 | fs-marks | 18.32796 | 9.15158 | 1.01767 | 18.0098× | 8.9927× |
| Request | 2 | fs-range | 19.04667 | 9.34137 | 1.01679 | 18.7321× | 9.1871× |
| Request | 2 | fs-step | 19.58892 | 8.71596 | 0.91108 | 21.5007× | 9.5666× |
| Request | 2 | All four | 74.75442 | 36.12150 | 4.08859 | 18.2837× | 8.8347× |
| Parent | 1 | fs-changes | 71.12654 | 47.72729 | 40.39663 | 1.7607× | 1.1815× |
| Parent | 1 | fs-marks | 108.10550 | 46.80796 | 40.10842 | 2.6953× | 1.1670× |
| Parent | 1 | fs-range | 61.44754 | 46.80667 | 35.50558 | 1.7306× | 1.3183× |
| Parent | 1 | fs-step | 52.82254 | 42.40396 | 33.38783 | 1.5821× | 1.2700× |
| Parent | 1 | All four | 293.50213 | 183.74588 | 149.39846 | 1.9646× | 1.2299× |
| Parent | 2 | fs-changes | 50.61954 | 40.22433 | 32.54971 | 1.5551× | 1.2358× |
| Parent | 2 | fs-marks | 50.69763 | 40.21833 | 31.74500 | 1.5970× | 1.2669× |
| Parent | 2 | fs-range | 51.82575 | 41.63650 | 32.93138 | 1.5737× | 1.2643× |
| Parent | 2 | fs-step | 51.21600 | 39.92229 | 31.75021 | 1.6131× | 1.2574× |
| Parent | 2 | All four | 204.35892 | 162.00146 | 128.97629 | 1.5845× | 1.2561× |

The first turn had a higher total parent time across all methods. This small test does not estimate that variability. Operating system caches could already be warm. A process boundary may be required by the application. An in-process extension has different isolation properties. Use only trusted inputs that fit the documented languages.

[Raw records](three.jsonl) · [Per-request driver](one.py) · [Analysis and collection](three.py)

From this directory, `python3 -IBS -bb three.py verify` checks the result table, original output fingerprints, recorded binary identities and timing schedule. On the measured Mac with the same releases, set `LC_ALL=C` and run `python3 -IBS -bb three.py collect launcher-folder firststep-folder new.jsonl` to collect new observations. Use full paths to the two extracted bundle directories.

## If the caller has no running Python interpreter

**Launch the FirstStep executable directly when the only reason to start Python is to issue this command.** In a second test an outside observer launched either FirstStep itself or a new Python 3.15.3 interpreter with a minimal module caller. Both paths received the same command arguments, read the same files and produced exactly the same output bytes. Neither timed path used the Direct Launch extension.

The full clock begins just before launching the executable or interpreter. It ends after collecting the streams and exit status. The observer is outside the timed interval in both cases. This follow-up used seven shuffled pairs per command per turn on the same Mac. Entries are milliseconds per median and each total sums four medians. A ratio above one favors starting the executable. Across the four jobs this was 3.24× and 3.26× faster than starting an interpreter for the module.

| Turn | Job | New Python process with module | Executable directly | Ratio |
| --- | --- | ---: | ---: | ---: |
| 1 | fs-changes | 34.57354 | 10.61529 | 3.2570× |
| 1 | fs-marks | 40.42546 | 12.89087 | 3.1360× |
| 1 | fs-range | 34.70079 | 10.96012 | 3.1661× |
| 1 | fs-step | 34.62300 | 10.12675 | 3.4190× |
| 1 | Total | 144.32279 | 44.59304 | 3.2364× |
| 2 | fs-changes | 34.00700 | 10.33687 | 3.2899× |
| 2 | fs-marks | 32.54042 | 10.08471 | 3.2267× |
| 2 | fs-range | 29.81104 | 9.09375 | 3.2782× |
| 2 | fs-step | 30.89904 | 9.52983 | 3.2423× |
| 2 | Total | 127.25750 | 39.04517 | 3.2592× |

The two comparisons have different starting points. In a running Python application the module can return a value without starting a second process. From a system that needs only a command's output, direct execution also avoids starting Python.

[112 observations](external.jsonl) · [Minimal Python caller](outside.py) · [Collection and audit](external.py)

Run `python3 -IBS -bb external.py verify` to check these records or `python3 -IBS -bb external.py collect firststep-folder new-external.jsonl` on the measured Mac with the matching FirstStep Mac bundle.
