# Distant windows on a logic trace

I inspected `native/text/CR/candidate.rs` lines 24–198 without running Rust. I found no counting defect. Short windows that cannot fit the word retain zero. Legal starts run from l through r − m inclusive. Reverse bucket filling preserves sorted positions. Every match contains the chosen token, and full comparisons reject false positives. Shift-And starts a prefix at every byte, preserving overlaps through length 64. Sharing sorted hits avoids rescanning overlapping windows for one word.

At n = 4,096, the example requests all 512 nine-byte binary words in the first and last 128 bytes. CR groups each word across the entire 32,768-byte trace. Its 512 × 32,760 possible starts exceed the pair directory threshold of 786,432. The square wave before shutdown contains 32,632 complete starts. Its four phases supply at least 8,158 occurrences of each binary pair at every offset. Eight times that exceeds 32,760, so all 512 Shift-And scans together require 16,777,216 byte updates after indexing.

When distinct words outnumber starts within identical bounds and length, count exact slices at every start. Two frequency maps need 240 nine-byte updates and 1,024 lookups. Slightly shifted windows could repeatedly index the same bytes and store mostly unique slices.

`native/planner.rs` selects `text_2` here. I could not verify its mapping to CR.
