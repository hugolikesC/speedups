# Stable two-key sorting with work deferred until a tie

[Study question and design](PLAN.md) · [What the strongest control did](SUMMARY.md) · [All timing rows](RESULTS.md) · [Compiled comparison](../native-ties/README.md) · [Package API](../../../docs/order.md)

On one Apple Silicon Mac, the selected Python method DC beat sorting on a full pair key in total at 4,096 rows. A fixed handwritten dictionary grouping method, Buckets, was faster than DC on both builds. DC uses a moving cutoff to keep the contenders for a short result. For larger requests it performs two stable sorts. The released `rank_once` uses grouping on those larger requests. The original timing tables apply to DC.

## Check the records

In a complete checkout, enter this directory. With Python 3.10 or newer these commands do not need a compiler, network connection or Git history. The audit uses the sibling compiled study’s JSON files, and checks both studies independently of the runners.

```sh
python3 -IBS qualify.py --check
python3 -IBS driver.py verify
python3 -IBS tables.py --check RESULTS.md
python3 -IBS audit.py .. --self-test
```

The [specification](oracle.py) checks object identity, multiplicity, order and callback budgets. It includes repeated references, equally valued distinct objects, long integers, embedded nulls, unorderable payloads and very large limits. Calls on repeated references are observable only by their combined multiplicity. All 15 entries passed the valid-input suite. The [receipt](eligible.json) records the counts. No candidate or application was excluded. Application authors knew their domain and requested data shape. The [72 checksums](reserved.json) were committed with the development data before the choice. One file receipt contained an unsolicited description of the assigned distribution and checks. The source and measurements of the 72 remained outside the selection run.

## Read the raw files

Each [development](development.json) and [confirmation](confirmation.json) job names the application and size. It records the requested limit, size of the largest primary group, number of relevant tied rows, untimed callback counts and fingerprints of input, keys and exact output positions. The per-version `data` arrays contain the code, size and timing rows in that order. Match each timing row, in nanoseconds, to the corresponding list of method names in `rounds`. Each result is the exact tuple of original rows. The per-build totals in [choice.json](choice.json) use twice the nanoseconds to keep half-integer medians exact.

## Rerun locally

Use a fresh scratch copy to avoid replacing records. Retain the source, eligibility receipt and case directories. Move the seven files named below to another directory in that scratch copy first. Set `P13` and `P15` to CPython 3.13 and 3.15 on Apple Silicon. The reporting code targets the recorded environment. The data are deterministic with the specified interpreter builds. Timings and the resulting choice can change.

```sh
mkdir recorded
mv development.json development313.json development315.json choice.json confirmation.json confirmation313.json confirmation315.json recorded/
"$P13" -IBS -bb driver.py freeze development
"$P13" -IBS -bb driver.py trial development
"$P15" -IBS -bb driver.py trial development
"$P15" -IBS -bb driver.py choose
"$P13" -IBS -bb driver.py freeze confirmation
"$P13" -IBS -bb driver.py trial confirmation
"$P15" -IBS -bb driver.py trial confirmation
"$P13" -IBS -bb driver.py verify
"$P13" -IBS -bb tables.py
```

The recorded runs used a wrapper requesting lower scheduling priority. The timing files preserve the effective nice value. Unrelated system activity and warm caches were possible. Reconstructing the record checks consistency. It cannot authenticate elapsed wall time. The [independent verifier](audit.py) pins the published recordings, so use it on the originals.
