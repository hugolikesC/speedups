# Print shop proof notes and review queue

A small print shop prepares paper swatch booklets. Editors upload complete snapshots of the copy, sometimes while a note is still being typed. Several jobs can be in progress at once. Each input is a tuple of job number, version number and plain bytes. The latest upload for a job becomes its current copy. Version numbers label replies and need no arithmetic.

Every upload produces a ticket with the job number, version, outstanding note count and next action. For example, changing `[S014] [[check weight]` to `[S014] [[check weight]]` preserves the count of one but changes the action from **repair markup** to **resolve notes**.

## Reading the copy

Outside a note, `[[` opens one and increments the count. The first following `]]` closes it. Notes cannot nest. An opener inside a note is ordinary text, as are unmatched closers outside. All other bytes pass through, including single brackets in stock codes. An unfinished note counts once.

Empty copy gets **await copy**. An unfinished note takes priority over complete notes. Once all notes are closed, the editor must still resolve and remove them. Nonempty copy with no notes gets **make proof**.

## Two implementations

`direct` walks each snapshot with alternating `bytes.find` calls for the next opener and closer. It searches forward from the end of each match.

`integrated` starts one weighted scanner per job and keeps that job’s latest snapshot. The scanner remembers whether it is inside a note and whether the previous byte could be the first half of the next delimiter. Only the second opening bracket earns a point. The terminal state identifies unfinished markup.

On each revision, `bounds` finds the longest common prefix and then the longest disjoint common suffix. Replacing the old middle with the new middle gives the exact new bytes in one minimal contiguous splice. The scanner receives that replacement through `edit`. It carries state across both cuts, so inserting a single bracket can complete a delimiter even when its partner lies outside the splice. A retained suffix can reuse a previous calculation when its incoming state matches.

## Workloads and limits

The local stream resolves individual comments, completes drafts and appends cards. The turnover stream brings in more jobs and reorders cards when the stock list changes. Distant changes can put most of the copy inside one splice. Opening a note can also change the interpretation of an entire suffix. Each job needs its own scanner and snapshot. Setup, comparison, copying and index maintenance can outweigh a fresh built-in search.

Run `python3 -B -S check.py` with the supplied package on the Python import path. Checks cover hand-calculated interleaved versions, all 121 strings of up to four bytes over `[`, `]` and `x`, and exact splice reconstruction. They exercise all three strategies with and without verification. The reported bytes outside edits are a property of the inputs. They exclude initial uploads and do not count actual scanner reuse.
