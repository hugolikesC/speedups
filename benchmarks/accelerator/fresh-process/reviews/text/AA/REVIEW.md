# Many station codes in one log

I found no correctness defect by inspection of `native/text/BY/candidate.rs`. I did not execute Rust. Short words need no skip table. For an m-byte word, a match starting 1 through m−2 bytes later must align the window’s final pair with an earlier pair in the word. An absent tag permits advancing m−1 bytes. Collisions can only shorten skips. Full comparisons verify hits. The dense fallback resumes at the next candidate. Its lanes share context but count disjoint starts, with an odd final start checked separately.

At 4,096 check-ins, 1,024 distinct eight-byte station records share one 32,768-byte interval. BY examines 32,761 starts per request, or 33,547,264 windows. Each window has eight source-level byte comparisons. Compilers can combine comparisons. With 128 distinct words in the sample, `native/planner.rs` selects `text_2` here. The reviewed files do not establish whether that name denotes BY.

For many eight-byte words with identical bounds, index the requested words as exact 64-bit integers. Slide one byte at a time through the interval, updating matching counters at all 32,761 starts. Read counters in request order, including duplicates. This preserves overlapping matches. With few words, allocating counters and probing a dictionary at every start can cost more than direct comparisons.
