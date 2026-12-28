# Compare integer programs across complete streams

This study reruns the [published applications](../README.md) with new seeds and an integer-specific API. Each timed call receives a complete stream, builds one operation and returns every frame. The [plan](PLAN.md) fixes ten methods and the comparisons before timing. The earlier applications were already known when this follow-up was designed.

Run from `benchmarks/accelerator/integers` in an intact checkout. Use the standard library and trusted local files. Verification and reporting work without a compiler. Execution and the synthetic check use regular GIL CPython on macOS or Linux with a C11 compiler and matching Python development headers. They build local code in a temporary directory, load the resulting extension and remove it on exit. No package installation or downloads are needed.

## Published measurements

[Full results](RESULTS.md) · [CPython 3.13 timings](py313.json) · [CPython 3.15 timings](py315.json) · [Source lock](sources.json)

The native method beat direct calculation on both ordinary seeds and both interpreters in 87 of 99 applications. It beat the fastest of the three general controls in 70 and the best comparison including specialized code in five. Large losses against strong alternatives remain. The ordinary direct-to-native ratio of total median times was 2.27× and 2.25×. With adverse inputs the same ratios fell to 0.88× on both builds. The [guide](../../../docs/integers.md) explains the callback contract.

The 18 timed groups alternated between interpreters. Other project timing jobs used the same exclusive lock. All results are from one shared macOS arm64 machine. Other activity and startup effects can matter. Both full records were replayed and both versions regenerated the same tables. A replay checks answers and counters, leaving the original time observations unchanged.

## Read the results

With the published records in place, check their structure and regenerate the Markdown table.

```sh
python3 -I -B -S driver.py --verify py313.json py315.json
python3 -I -B -S tables.py py313.json py315.json --out local-report.md
```

`--verify` checks source and input locks, job coverage, counters, round order, timing shape and partition digests. Reporting pairs applications across builds and identifies failures or work disagreements. Neither operation runs applications. For independent execution use `--replay` with one or more recordings, including individual chunks. This rebuilds the native engine from pinned source, recomputes the reference, compares all replies and checks the work evidence without a clock. It cannot prove the authenticity of the timing numbers.

```sh
python3.13 -I -B -S driver.py --replay py313.json
python3.15 -I -B -S driver.py --replay py315.json
```

The main ratio divides the fastest median among Direct, Frame, Across, Special and the previous Integrated recipe by the new Native median for the same job. Above one favors Native. Warm-ups stay in the raw JSON and are excluded from every median. The report shows adverse traffic, individual losses, startup costs and repeated wins separately. Aggregates count only complete, paired evidence.

## Check the runner

```sh
python3 -I -B -S -bb check.py
python3 -I -B -S driver.py --check A
```

The first command uses synthetic fixtures only, a real local build and fabricated clock increments. It tests order balance, ties, exact gates, missing and invalid slots, a wrong answer, changed sources, corrupt evidence, chunk assembly and replay. The second command runs one registered application with the two study seeds and checks every method once per job. Omit the code to inspect all slots. A single-slot check exits unsuccessfully on exclusion. The full scan lists every exclusion.

## Reproduce a recording

Retain the registered `sources.json`, `eligibility.json` and both package snapshots. Run each version sequentially on one quiet host. All output paths must be unused. The measurement command requires the literal hash seed below and therefore omits `-I`. Use a clean environment with no custom module paths.

```sh
set -eu
mkdir local
for tag in 3.13 3.15
do
    py="python$tag"
    for part in 1 2 3 4 5 6 7 8 9
    do
        PYTHONHASHSEED=280173 "$py" -B -S driver.py --measure \
            --batch "$part" --out "local/$tag-$part.json"
    done
    "$py" -I -B -S driver.py --join local/"$tag"-*.json --out "local/$tag.json"
done
python3 -I -B -S driver.py --verify local/3.13.json local/3.15.json
python3 -I -B -S tables.py local/3.13.json local/3.15.json --out local/RESULTS.md
```

Only a new study needs enrollment. The parent [source lock](../sources.json) must already match its files. Put the complete new release source files under `frozen/speedups/`, without binaries or bytecode caches. Freeze before running any applications, generate the oracle registration once, then check for identical registration on the second interpreter. A second `--admit` only checks an existing registration.

```sh
python3.13 -I -B -S driver.py --freeze
python3.13 -I -B -S driver.py --admit
python3.15 -I -B -S driver.py --admit
```

The manifest binds exact bytes. Hashes can detect drift relative to trusted records. They provide no protection against someone replacing the entire study. Different compilers or temporary paths can change the new binary digest.
