# A changed byte no longer spoils a million-byte shortcut

A file can be mostly regular without repeating from beginning to end. A sensor changes once, a display briefly lights every segment, a crossing adopts a different signal cycle. An earlier FirstStep experiment could prove a long stretch safe to skip, but changing one byte in the interior made that advantage disappear. FirstStep 0.3.0 tries again on the other side of a change.

Take a million readings. The first 400,000 add one to the current level. The next adds seven. Each remaining reading adds two. A second counter adds up the level after every reading, so even the position of the seven matters. The new scanner reaches a level of 1,600,005 and an accumulated total of 680,003,800,000. It invokes the ordinary update seven times and skips 999,993 invocations. The tool still reads and checks the bytes. The skipped work is the program that would otherwise run on each byte.

There are two separate checks. First the scanner must establish that a block really repeats. It compares the actual slices and keeps up to 32 disjoint regions. Then it needs a reason to advance the program. A return to the same complete state can establish a cycle. Otherwise a handful of observations can suggest how the counters change. The engine has to verify the proposed rule across the entire jump, including arithmetic checks. A convincing guess alone buys nothing. Each gap starts with the real output from the last confirmed step.

We fixed the implementation and test criteria before opening eight new input generators. Each produced a million expanded bytes. Twelve known programs handled every input. The second pass changed the data and seeds and reversed the order. Each job used three shuffled blocks of ten methods. Combined with three earlier comparison streams and two operating systems, that made 15,840 observations. Both systems ran on one ARM64 processor.

The first-answer clock starts before import in a fresh interpreter with the source and input ready. It includes discovery, proof, any required compilation and the answer. Across the 96 primary jobs, FirstStep 0.3.0 took 1.45 and 1.54 milliseconds per job on the Mac. The 0.2.0 release took about 2.85 on each pass. That gave total ratios of 1.97× and 1.85×. The same 88 jobs won both times. Debian in a virtual machine gave 2.98× and 2.77× with 89 repeated wins.

Python supplied two comparisons for each job. The literal loop lost every time. Choosing the faster of that loop and an alternative Python solution made the test harder. On the Mac the total ratios were 15.92× and 14.91×, yet only 60 jobs gained more than tenfold twice. The target was 64. Debian cleared it with 73 jobs and total ratios of 42.22× and 39.95×. A large total can hide an uneven result.

Starting a whole process changes the answer again. On the Mac the standalone command beat the earlier command by 1.09× and 1.15× overall. Dedicated C executables won in aggregate there. On Debian the new command beat even the unchecked C program by 1.40× and 1.35×. Those measurements include launch, input reads, output and exit. Filesystem caches could already be warm.

Every primary job used multiple advances in both passes. Counting just the primary jobs, the scanner skipped 95,260,381 of 96 million updates in the first pass and 94,570,171 in the second. The proof still had to do real work. Even so, an image test with long stripes and a 911-byte gradient took about 11% longer on the Mac than in 0.2.0. Uniform random data showed little change. All twelve programs recovered the advantage on the separate single-byte damage check.

The eight sources were designed to contain structure and the same twelve functions recur across them. This study shows that useful work can be discovered and avoided within the first request. It leaves open how often that pays on ordinary files.

[Results](RESULTS.md) · [Try the example](USAGE.md) · [Test plan](PLAN.md) · [Mac](TABLES.md) · [Debian](linux/TABLES.md)
