# First-run scans of an actual file

Can one installed command read a new Python byte loop, open a separate data file and return an answer faster than running that Python function normally? We tried twelve development files and twelve more from a separate contributor. The second set stayed sealed until the engine and the comparison were published. Each program had an ordinary solution and a separate Python control that could use standard library functions, tables or a different algorithm.

The main input contained one million bytes from the public source of earlier experiments. ByteStep beat the better Python command on all twelve new programs on both passes of both systems. The Python commands took 3.52 and 3.49 times as long in total on macOS and 9.40 and 8.90 times as long on Debian. The twofold goal required nine repeated wins. Both systems passed it. The tenfold goal failed on both. Running the tests again with one million pseudorandom bytes also gave twelve repeated wins on each platform.

## What happens on a first request?

The caller supplies the function, its name, the input file and a seed. The command reads the bytes and checks the source. A short scan can run in the interpreter. On longer jobs the engine may derive a lookup table or compile the loop for this machine. All these costs appear in the measurement. The next command gets no table, native code or saved answer from this one.

Imagine counting which bytes in a terminal log are control codes, printable characters or high bytes. The next byte cannot see the running totals. We can count occurrences of each byte value in one pass, then calculate the totals from those counts. A scanner that handles escaped separators has to remember more. The same symbol can mean different things depending on what came before it.

ByteStep looks for counters that cannot affect future decisions and separates those counters from the control state. It tries all 256 possible bytes at every reachable state, up to a fixed limit. It records the change in each counter and the next state. A bound on every prefix protects signed arithmetic. A character can be ignored only if it changes nothing in every possible state. When the checks cannot establish a shortcut the command returns to a checked native loop.

## How much time did the analysis save?

We ran a second mode of the same executable that always compiled the loop. On the source file, four of the twelve new programs qualified for tables. With the bytes in memory and all the analysis charged, the forced compiler took 1.90–2.07 times as long as automatic selection for these four on the Mac. On Debian it took 1.77–1.95 times as long. The character counter improved more than fourfold twice on both platforms. The escaped separator scan could lose despite qualifying.

The other eight programs still ran as compiled loops. On Debian their average calculation cost rose by about 17–35 microseconds. On the Mac it fell slightly. Some timing variation is unavoidable. Across the twelve files the extra analysis improved calculation speed by about 11–17%. The much larger ratios against Python commands also include a different runtime and startup path.

## Where ordinary code wins

On 64 bytes, an already available Python function beat the new calculation on every new file. Timing entire commands reversed that outcome. A built-in Unicode decoder also won on the valid source sample with the bytes in memory. A dedicated C executable prepared in advance for each program kept a lower total on both large inputs.

The same 2,592 observation positions appear in each archive. Inputs, answers, method schedules and routes agree across systems. All timings remain available.

These are synthetic programs with some overlapping tasks and real or generated input bytes. The Linux guest ran on the same physical Apple Silicon Mac. No claim extends to arbitrary programs or separate hardware.

[See the comparisons, exact algorithm and replay instructions](RESULTS.md).
