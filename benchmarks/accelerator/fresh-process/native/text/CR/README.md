# Counting overlapping byte patterns in windows

Group requests by word and discard windows too short for a match. For each repeated word, collect matching starts in order from the earliest left boundary to the latest right boundary. A word of length m fits exactly when its start is at least l and less than r + 1 − m. Two binary searches count those starts. Single requests can count matches directly.

Short scans compare every alignment. Longer scans use Shift-And, whose bits represent all matching prefix lengths ending at the current byte. Starting a new prefix at each byte preserves overlaps.

When enough scanning is possible, build sorted position lists for bytes or adjacent pairs. A rare token at a fixed offset identifies every possible match. Check the complete word to reject false positives.

Reusing one hit buffer bounds storage. Many distinct words with frequent tokens can still require a full scan each. Widely separated windows can also waste work on gaps.
