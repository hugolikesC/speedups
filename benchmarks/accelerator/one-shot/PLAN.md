# Can one compiled command save time from launch through output?

The previous [full launch comparison](../vault-launch/RESULTS.md) found that a faster inner scanner alone failed to save time consistently. Compare whole commands on the same tasks, with one additional collection created separately. This plan is frozen before new timing. The executable and Python implementations will be fixed before integrating the new templates.

## Methods

The first three methods use the same [index script](../vault-launch/index.py) and the original installed modules from the [scanner comparison](../native-headings/PLAN.md). **Reference** uses a regular expression. **DL** searches marker positions. **Native** calls a compiled CPython extension once per batch. All three serialize with the standard JSON module. **Lean** is a new standalone Python script with minimal imports and direct JSON quoting. **Command** is one already compiled standalone Go executable. It can combine file access, scanning and output without starting Python.

All five methods read the requested sources on each call and produce the full UTF-8 JSON bytes. The executable runs with one Go scheduler slot. There is no persistent process, stored answer, cache of document contents or installed service. Both Python builds use the same Go executable. Each comparison includes Python interpreter startup when applicable, loading the command, importing modules, discovering files or archive members, reading, validation performed within the command, parsing, producing the complete answer, pipe transport and process exit. Start the parent clock immediately before spawning and stop after the output has been collected and the process has exited. Helpers outside the clock check every output byte, status and stderr. Keep the 15-second deadline. Report a separate single local build time for Command, which can benefit from existing compiler caches. Do not claim a download, build or installation gain.

## Tasks

Use the exact [first vault edition](https://github.com/hugolikesC/speedups/releases/tag/galaxy-v1.0.0), including the [previous workload and output checks](../vault-launch/PLAN.md). Use trusted ordinary UTF-8 files with NFC filenames, no links and no ambiguous names. The chosen grammar is the project's heading subset. This experiment does not test the performance of the Obsidian app.

1. **Folder** reads all 500 notes from the extracted distribution. Eligibility requires exactly the earlier 103,220 output bytes.
2. **Separate** reads 150 generated notes from a different directory. Fifteen separate authors supply one document template each without seeing the command implementations. They know the general task. For each two-letter code in DA through DO order, generate ten files named `CODE/NN.md` from 00 to 09. Replace `%p` with the two-digit page number. Repeat the cycle enough times for the raw unexpanded cycle bytes to reach 16,384, replacing `%r` within the cycle with a four-digit repetition index starting at 0000. Prepend the intro once and append the end once. Derive the exact ordered JSON using the [literal line parser](../headings/oracle.py). Preserve line endings and duplicates.
3. **Zip** reads the original vault straight from the downloaded ZIP. Output equals Folder.
4. **Home** reads one extracted note. The answer must match the earlier 78 bytes.

Folder and Separate jointly decide the primary outcome. The new panel challenges transfer to different layouts under the same grammar. It is designed data, not a sample of independent repositories. Zip and Home are secondary. Do not pool different tasks or multiply ratios across studies.

## Schedule and decision

Use the same host and ordinary CPython 3.13.18 and 3.15.3 as before. Run builds serially with no other project measurements active. Use one fresh child per observation. Arrange arms as Reference, DL, Native, Lean, Command. In zero-based round `r` add `r modulo 5` to each index of `0, 1, 4, 2, 3` modulo five. Reverse the resulting order in rounds 5 through 9 and 15 through 19. Reverse each order again for 3.15. Rotate Folder, Separate, Zip, Home left by `r modulo 4`. Over 20 rounds each arm occurs four times in each position, each pair occurs in each order ten times and each distinct ordered pair of neighboring arms occurs four times per task. The schedule totals 400 observations per interpreter.

Before timing, check sources, build, input and expected-answer fingerprints. Qualify all 20 task and method combinations per interpreter with clocks disabled. Check generated panels against the independent line parser. A failed qualification blocks timing. During timing, retain a timeout, nonzero exit, unexpected stderr or wrong output and skip only later calls to that method for that task and build. Keep all other arms. Do not replace failures or remove outliers. Missing primary observations leave the verdict inconclusive.

For each task, build and control, compute control time divided by Command time within each round. Report exact paired medians before rounding, the ratio range, raw win, tie and loss counts and median elapsed times. For a practical win require the paired median to be at least **1.20×** and Command to win at least **16 of 20** rounds against **every** control on both primary tasks and both builds. All 16 conditions must pass. Otherwise say which failed. No alternate winner or threshold after measurement.

Verify the sealed records and regenerate the tables without measuring. Supply a fresh no-clock replay for matching installations. Timings on one host with potentially warm filesystem caches cannot establish a universal speedup. A difference between two complete commands can reflect toolchain, process startup, file access, scanning, serialization and other work. It cannot identify the effect of any one change.
