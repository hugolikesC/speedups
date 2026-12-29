# One match per heading or fence

A document without a hash returns immediately. The expression searches for literal newlines. It needs a temporary newline at the front only when the first character could start an indented line, a heading or a fence.

The expression scans back from the end of a heading to find the last character worth keeping. Attached hashes stay with their word. In “# C## ###” the middle pair survives because a separate closing run follows it. Each check after a hash can cross only the spaces and tabs immediately after that hash.

A single match skips an entire fenced block. A closer must repeat the opening run, with only more of the same symbol and optional spaces or tabs allowed afterward. Each failed check stays on one line. The end of the document always succeeds, preventing retries with shorter openers.

Long fences can cost memory because the regex engine can keep a retry point per line. Collecting the matches also uses space. First use includes regex compilation.
