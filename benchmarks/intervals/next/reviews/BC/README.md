# Replaying text layout across edits and repetitions

Run `python3 -B audit.py path/to/interval.py path/to/candidate.py` with the reviewed Python modules. The audit checks both implementations against an independent calculation. Any mismatch raises an exception and terminates the check.

Tokens occupy one to eleven columns. A token starts a new line when it would overflow an eleven-column strip. The incoming state is the number of occupied columns. Each output record gives the absolute token position, starting column, width and a Boolean indicating a line break. Repeating a token preserves its original position.

The callbacks track occupied columns and concatenate ordered traces. The oracle walks the requested positions using remaining space. Item and contribution wrappers reject comparison, hashing, truth tests and mutation. The checks distinguish Booleans from integers and revisit every saved reply after releasing both engines.

## Scenarios

- Editing changes token widths in a document, previews local ranges and repeats individual tokens before checking full layout.
- The adversarial trace repeatedly changes two small regions of a 73-token strip. Even untouched gaps can need different layouts when their incoming states change. The trace varies one region alone, moves both within their blocks, changes six of eleven blocks together, writes the same position twice and interleaves enough subranges to displace exact answers. The last block is short.
- Long repetitions use a compact summary of length, break count, sum of local break positions and sum of absolute break positions. Joining moves the right break positions by the left length. For a repeated width the oracle computes how many tokens fit on the first line and uses an arithmetic progression for later breaks. This covers a transient followed by a cycle and counts through the maximum signed 64-bit integer.

## Checked operations

| Scenario | Queries | Repetitions | Replacements | Clears |
|---|---:|---:|---:|---:|
| Editing | 48 | 24 | 24 | 3 |
| Two regions | 207 | 67 | 15 | 1 |
| Long repetitions | 0 | 148 | 3 | 1 |

Both implementations matched the oracle on all 541 operations per engine and all 988 saved replies. These finite checks cover one state machine. Other transition graphs and contribution laws remain untested. A node storing just one incoming state can repeatedly lose reuse when two different states alternate, even when the underlying text stays fixed.
