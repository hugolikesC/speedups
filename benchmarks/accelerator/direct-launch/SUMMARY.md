# Faster first commands across three Python versions

Many small Python programs start by asking another program to do something. They count lines, select records, run a calculation or read a tool's output. Can one change at that boundary improve the very first answer across unrelated tasks?

We built a small native launcher for macOS. It accepts an absolute executable path and literal arguments. It creates a new child with null input, captures standard output and standard error separately and returns the exit status and both byte strings. No server starts in advance. The launcher has no prior results and does not need to understand the program it is starting. The dedicated launcher changed no child program. Its single entry point kept the setup small, and the operating system closed extra file descriptor by default. Ordinary local caches could still be warm.

The comparison used 24 tasks. Sixteen were ordinary system utilities, including sorting, filtering, cutting fields, counting lines and comparing files. Four started Python itself. Four used the FirstStep executable for range, byte and state calculations. Some jobs deliberately returned a nonzero exit status. A separate standard-library run established the correct status and output bytes before timing. Both paths had to match them exactly.

We ran the panel on one ARM64 Mac under CPython 3.10, 3.13 and 3.15. Each observation started a fresh parent interpreter. Each of two passes included five shuffled pairs per command. The second pass changed input sizes and reversed the schedule. That produced 1,440 observations. The comparison used the median for each command and added the times before dividing.

The first clock begins just before the parent imports its launcher. It stops once the parent has the child's exit code and both output streams. All 24 commands won twice under every tested Python version. The total ratios were 1.60× and 1.64× on 3.10, 2.02× and 2.01× on 3.13 and 1.94× and 1.95× on 3.15. Twenty of the 24 jobs on 3.13 exceeded a twofold gain on both turns. None exceeded tenfold twice on any tested version.

A separate clock includes starting the parent interpreter, running the command, collecting the response and exiting. Those ratios ranged from 1.21× to 1.27×. The time for the first call alone, after importing the launcher, improved by 1.12× to 1.17× in aggregate. The smaller differences reveal where most of the savings come from.

On 3.13, importing the standard launcher took about 9.5 milliseconds in these fresh parents. The extension took about 0.48 milliseconds. The first answer took about 21 milliseconds through the standard path and about 10 through the extension. A large import ratio does not describe the time needed to get a real answer.

We then gave the standard method its import in advance. In 480 additional observations, both Python 3.15 parents loaded the standard launcher before the inner clock. The native path still had to import its own module. The same jobs now showed total first-answer ratios of 1.037× and 1.075×. Eighteen commands won twice. Whole-process gains fell to about 1.3% in the speed ratio. The follow-up missed the original improvement threshold.

The most promising use is a short script that would otherwise import the standard process library for a single command. Code that already uses it has much less to gain. The extension also has a narrower contract. It expects a trusted finite child, an absolute path, a single-threaded parent and at most eight MiB on each stream. It offers no timeout or interactive input. Its separate checks covered binary data, concurrent output, error handling and inherited descriptors under six Python versions.

These examples show that a first-run improvement can cross program boundaries. They do not establish the same improvement on other machines or on jobs dominated by the work inside the child.

[Results](RESULTS.md) · [Tables](TABLES.md) · [Follow-up](ready/TABLES.md) · [Build and limits](README.md)
