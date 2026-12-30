# What the combined accelerator speeds up

Start with [the package guide](../../docs/accelerator.md) and [the installed demo](../../docs/command-line.md). For a new program, [compare first answers in fresh processes](../../examples/first/README.md) and keep the current implementation as a control. Test your common inputs and at least one where almost everything changes.

## Pick the closest comparison

The thirty-five studies below ran on one shared arm64 Mac with ordinary CPython 3.13.18 and 3.15.3. Five studies included the project's own documentation or its published vault. The remaining comparisons use controlled workloads. The figures in each pair follow that order. They describe the source revisions pinned in each study. The experiments use different inputs, baselines and timing boundaries. Adding or multiplying the ratios would give a misleading prediction.

| Question | What happened | Where to look |
| --- | --- | --- |
| Does the original portable pipeline save work? | It beat direct evaluation on every ordinary repeat in 52 of 99 applications. None beat the strongest per-job choice consistently. | [First pipeline](RESULTS.md) · [Method](README.md) |
| Does the integer loop help? | The native version beat direct evaluation in 87 of 99 applications on both ordinary seeds and builds. Five beat the best control including a specialist. Aggregate ratios against direct were **2.268× and 2.249×** on ordinary traffic and **0.883× and 0.875×** on adverse traffic. | [Integer pipelines](integers/RESULTS.md) · [Method](integers/README.md) |
| Do different components compose well? | The default application beat the author's ordinary solution on both interpreters in 36 of 99 local cases. On high turnover that fell to two. | [Complete example programs](recipes/RESULTS.md) · [Sources](recipes/README.md) |
| Is it worth translating an entire byte range? | Across 14 full byte jobs the ratio was 24.785× and 24.111× against a Python loop. Against the faster of the loop and lazy memoization it was 3.335× and 3.599×. A tailored implementation won all 14. | [Bytes and tables](domains/RESULTS.md) · [Method](domains/README.md) |
| Should the library always compute all valid IDs? | Only 33 of 99 applications declared a finite range. The entire table lost to the native integer pipeline on all 132 tested streams per build. | [Declared ranges](declared/RESULTS.md) · [Coverage](declared/COVERAGE.md) |
| Are fewer calls enough to win? | The original checked editor reduced work but lost all 14 explicit edit comparisons to the block editor on both builds. | [Initial ordered edits](edits/RESULTS.md) · [Findings](edits/FINDINGS.md) |
| Which editing changes earned their place? | Both upgrades passed the predeclared tests on 14 streams. Native snapshots reduced aggregate time by a factor of 13.099 and 12.669 against the older checked version. Against the faster full-scan control, the factors were 1.088 and 1.025. | [Upgraded edits](edits/next/RESULTS.md) · [Criteria](edits/next/PLAN.md) |
| What happened to the 99 proposed inner loops? | Six finalists ran on 40 new streams. The top candidate had a small geometric mean gain over the faster of two controls, with substantial individual losses. | [Screen](kernels/DEVELOPMENT.md) · [Confirmation](kernels/RESULTS.md) |
| Did the screening winner transfer? | Trying delayed index construction in the checked engine caused a worst slowdown of 3.28×. The default stayed unchanged. | [Follow-up](deferred/RESULTS.md) · [Decision rule](deferred/PLAN.md) |
| Can the library choose between complete implementations? | A single learned choice per recipe cut total time by 6.8% and 5.3% after training. Estimated payback took 258 and 331 four-job cycles per recipe with this mix. | [Whole-job selection](selection/RESULTS.md) · [Short report](selection/SUMMARY.md) |
| Does application knowledge help? | With custom groups, total time after training fell by 16.4% and 15.2%. Charging for training, the reference won every first cycle. This experiment used a different pair of jobs per recipe. | [Per-application grouping](locality/RESULTS.md) · [Inputs](locality/README.md) |
| Can a saved choice skip training? | Loading the bytes in memory took 6.1–8.5 µs across six task and runtime pairs. The sensor mix recovered setup in four cycles with training examples supplied. The header and pricing mixes never recovered it. | [Saved choices](profiles/RESULTS.md) · [Method](profiles/README.md) |
| How does the automatic stream planner compare? | On five portable tasks, it cut summed steady time by 42–44% against the default configured route. Handwritten Python won 18 of 20 individual jobs on both builds and every first cycle. | [Built-in plans](streams/RESULTS.md) · [Method](streams/README.md) |
| What changes when you offer your own function to the planner? | On fresh jobs the existing function won every first cycle. After setup, the new plan saved 7.82–8.61% in total on 20 portable jobs and 13.40–17.60% on the 12 eligible jobs with the integer extension enabled. A minority of portable jobs won. | [Paired runs](baseline/RESULTS.md) · [Projected payback](baseline/POOLED.md) · [Method](baseline/README.md) |
| Can one batch repay startup? | On 65,536 repeated product labels the direct source runs took 87.21 and 81.57 ms from process launch. The no-training path took 60.05 and 57.59 ms. Its median beat direct on four of 13 cases per build with package sources. | [New interpreter](startup/RESULTS.md) · [Method](startup/PLAN.md) |
| Can a new rule choose on a single unseen frame? | On the 75 confirmation applications, CL cut summed ordinary first-frame time by about 11% against Direct. It lost the majority of individual comparisons and slowed down on adverse input. | [Screen](first/DEVELOPMENT.md) · [Confirmation](first/RESULTS.md) |
| How much does importing the accelerator cost? | With bytecode installed, deferring statistics cut import plus a tiny map from 5.71 to 1.17 ms and from 6.86 to 1.24 ms. This excludes interpreter launch. Asking for the counters immediately used most of those savings. | [Fresh imports](imports/RESULTS.md) · [Method](imports/README.md) |
| Does the new integer method help on one frame? | With a loaded extension, it beat Direct on 164 of 198 ordinary frames per build at about 1.36× in total. No individual frame paid for loading the separately built extension. | [First observation](first-native/RESULTS.md) · [Costs](first-native/README.md) |
| Can one map call save time across 99 new tasks? | It used 35.07% fewer conversions and cut total time by about 27% against Direct on each build. It lost most jobs and trailed a simple dictionary overall. | [First batches](first-maps/RESULTS.md) · [Call counts](first-maps/CALLS.md) |
| What if an existing function already handles a whole report? | Across 20 portable jobs, skipping training cut total time by 4.16% and 5.86% against the existing function. Two jobs drove the gains. Training anew took 203× and 194× as long as the no-training path. | [First report](on-demand/RESULTS.md) · [Method](on-demand/README.md) |
| Does an installed wheel beat direct Python from launch? | For 65,536 repeated labels the wheel finished in 49.65 and 46.05 ms against 75.32 and 76.02 ms direct. It lost on 262,144 unique shipping inputs. A separate prebuilt vs local compilation comparison came to 9.13× and 9.25×. | [New processes](installed/RESULTS.md) · [Study](installed/README.md) |
| Can the bundled map find repeats late? | On 5,940 first batches per interpreter after imports, its ratio against Direct was 1.82× and 1.81× overall, including 1.83× and 1.81× when repeats started halfway through. Handwritten specialists still won in total. | [Native map](first-bundled/RESULTS.md) · [Method](first-bundled/README.md) |
| Can portable code notice later repeats? | On 72 confirmation applications, CF achieved 1.090× and 1.157× in total against the portable map. Fully unique inputs cost more on both builds. | [Confirmation](portable-map/RESULTS.md) · [Development](portable-map/DEVELOPMENT.md) |
| Can distinct inputs still share work? | On 99 two-step applications the ratios for direct composition over the bundled method were 1.62× and 1.64× in aggregate. When each intermediate occurred 16 times the ratios were 4.43× and 4.78×. Unique intermediates offered little. | [Two-stage maps](stages/RESULTS.md) · [Method](stages/README.md) |
| Can one job repay installation? | With local pip installation included, neither two-stage method beat a bare direct call in any of 80 comparisons. With installation already paid, the 131,072-row shared-label job could benefit on launch one. | [Offline installation](new-install/RESULTS.md) · [Method](new-install/README.md) |
| Can local files skip the installation cost? | For 131,072 records with shared labels the single module finished 1.44× and 1.60× faster than direct Python from launch. A simple dictionary beat it on both medians. Direct won every large unique-label pairing against the module. | [Local files](no-install/RESULTS.md) · [Method](no-install/README.md) |
| Can the two-stage portable method avoid expensive misses? | BJ beat the original portable API on 2,458 and 2,389 of 2,592 confirmation jobs, by 1.255× and 1.215× in total. The ratios against a plain dictionary were 0.975× and 1.010×. | [Five finalists](dual/RESULTS.md) · [Screen](dual/DEVELOPMENT.md) |
| Can a smaller local helper cut setup? | From launch on 131,072 rows with shared labels, Blocks beat direct by 1.70× and 1.65×. A dictionary was slightly faster. The lean loader cut setup and cleanup from about 54–55 ms to 36 ms on that job. | [Seven methods](lean/RESULTS.md) · [What was timed](lean/PLAN.md) |
| Does this help with real documents? | On 4,224 references to 1,633 Markdown files, a first portable call with data ready was 2.21× and 2.23× faster than scanning for each occurrence. A one-pass dictionary and a specialized index each finished sooner by median. | [Heading index](real-docs/RESULTS.md) · [Corpus](real-docs/AUDIT.md) |
| What if every callback succeeds and each stage has one key type? | In confirmation AU achieved 1.204× and 1.110× against a fresh cache, and 1.095× against a dictionary on both builds. When neither step repeated, direct calculation finished slightly sooner overall. | [Five strategies](total/RESULTS.md) · [Selection](total/DEVELOPMENT.md) |
| Can the heading scan itself get faster? | DL won all 24 rounds on 2,003 held-back Markdown pages. Its paired median time ratios were 1.351× and 1.425×, including first imports and compilation of the scanner on in-memory input. | [Scanner confirmation](headings/RESULTS.md) · [Selection](headings/DEVELOPMENT.md) |
| How can the scanner win a first call and lose once loaded? | DL won all 30 comparisons when the reference had to import the regex library. It won six of the other 60. Across all conditions 20 comparisons showed at least a twofold slowdown. A separate routing rule failed its target. | [Fifteen stress cases](heading-cases/RESULTS.md) · [Method](heading-cases/PLAN.md) |
| Can a built scanner repay its import on a large batch? | On the same 2,003 pages, Native was 4.104× and 4.119× as fast as the regex baseline and 2.879× and 2.626× as fast as DL by paired median. DL still won first use for the single near-miss fence page. Building is a separate cost. | [Import and scan](native-headings/RESULTS.md) · [Method](native-headings/README.md) |
| Does a faster scanner shorten a complete launch? | On all 500 extracted vault notes, changing only the scanner gave ratios from 0.971× to 1.023× against the two Python controls. Two of four medians fell below one. The three methods agreed byte for byte in all 216 launches. | [Launch through exit](vault-launch/RESULTS.md) · [Method](vault-launch/README.md) |
| Can a standalone program deliver the whole answer sooner? | Across 800 launches, the compiled command won all 16 primary comparisons. Its paired median ratios against the quickest Python control on each collection were 2.24× and 1.97× on 500 notes, and 3.55× and 3.48× on 150 separately generated notes. Build time was extra. | [Complete commands](one-shot/RESULTS.md) · [Repeat](one-shot/REPEAT.md) · [Setup](one-shot/README.md) |
| Can a moving cutoff avoid expensive tie-breaks? | DC beat eager pair sorting by 1.77× and 1.71× on 72 reserved jobs. Grouping with a dictionary was faster in total. | [Portable ranking](ties/RESULTS.md) · [Method](ties/README.md) |
| Can a compiled grouping method improve on the best fixed Python control? | Chains beat dictionary grouping by 1.412× and 1.378× in total. Radix beat Chains on 51 of 72 individual jobs on each build. | [Compiled ranking](native-ties/RESULTS.md) · [Method](native-ties/README.md) |
| How much can a dedicated method for each format save? | Across 99 applications, individual Python specialists beat one shared native engine by 1.55× and 1.64× for complete output, and 1.66× and 1.76× for the first 16 rows. The tests used familiar generators with new seeds. | [Format specialists](tie-specialists/RESULTS.md) · [Method](tie-specialists/README.md) |

The [review of 99 specialists](transfer/README.md) describes which ideas require extra facts about the problem. For example, a complete lookup table requires a guarantee that the function works for every key it will precompute. The review is a classification of code, separate from the timed experiments.

The [first-use check](FIRST.md) runs independently evaluated complete integer jobs in a checkout or installed package, with optional native execution.

The [99-application stream check](STREAMS.md) compares the built-in planner against independent answers for 198 jobs plus 66 UTF-8 JSON outputs. It covers the current package or a supplied wheel. It makes no performance claim.

## Read the numbers

A time ratio above one means the candidate finished sooner. For example, 2× means half as much elapsed time. Most totals above divide sums of paired job medians. The first-call studies also report sums of single observations as specified in their plans. A geometric mean gives each job equal weight. A count of wins answers a different question again. A single slow job can dominate the total even if most jobs win.

The fastest control for each job is chosen after seeing measurements. It shows what a good alternative might achieve when the right method is known. The live selector must start from examples and pay for deciding. Count sample preparation, tuning, native compilation, loading and profile I/O where they matter to the caller. The native timing tables exclude compilation and loading unless stated otherwise.

## Explore different workloads

The [two-stage explorer](https://github.com/hugolikesC/speedups/releases/download/v0.21.0/two-stage.html) separates the first operation after import, a fresh installation and a first process with files ready. Run `python3 -I -B -S tools/explore_stages.py --out two-stage.html` to rebuild it. Use `--check` in place of `--out` to verify an existing copy byte for byte.

The [first-use explorer](../../tools/explore_first.py) shows launch and import medians, control noise and all tested sizes from the installed-wheel study. Open [the offline copy](https://github.com/hugolikesC/speedups/releases/download/v0.20.0/first-run.html) in a browser or regenerate it from this checkout with `python3 -I -B -S tools/explore_first.py --out first-run.html`. Replace `--out` with `--check` to verify a saved copy.

The [report generator](../../tools/explore_accelerator.py) produces one self-contained HTML file from the integer and selection studies. These two panels use different sets of 99 applications. A matching letter only indicates the order of entry.

~~~sh
python3 -I -B -S tools/explore_accelerator.py --out speedups-results.html
python3 -I -B -S tools/explore_accelerator.py --check speedups-results.html
~~~

Open `speedups-results.html` locally. The controls and table need no network connection. Source links open GitHub. The integer panel lets you vary the share of adverse inputs and switch to stronger baselines. The calibration panel charges for training once and varies the number of four-job cycles. Intermediate traffic mixes and repeated cycles are projections from measured times. The search box only filters the table. All aggregate figures still cover the complete panel.

## Check the evidence offline

Run from the root of a trusted source checkout with Python 3.10 or newer. The first command also works from an extracted source archive. The second includes the two experiments that read old package revisions from local Git history.

~~~sh
python3 -I -B -S tools/check_accelerator.py
python3 -I -B -S tools/check_accelerator.py --history
~~~

The [checker](../../tools/check_accelerator.py) invokes each study's validator and regenerates its published tables. It uses temporary files and leaves the recordings intact. To execute the workloads again, use the replay commands in the individual guides with the specified interpreters and pinned sources. Replay can check answers and decisions. It cannot establish that another computer will reproduce the timings.
