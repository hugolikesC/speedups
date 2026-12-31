# Counting overlapping words with rare fragments

Group words by the longest fragment width they support among 1, 2, 4 and 8 bytes. Scan directly when a group has at most twice the text length in legal starts. Otherwise index overlapping fragments of that width in sorted position lists.

For each distinct word, choose the fragment with the shortest list. A match at position p must contain that fragment at p plus its offset. Subtract the offset from candidate positions and compare the entire word to reject bucket collisions. Each start occurs once, including overlaps. Unique buckets for single bytes and fully indexed pairs give exact counts directly.

Binary searches restrict shared matches to legal starts per request. Separated windows can leave gaps to inspect. If candidate checks would exceed eight per input byte for one word length, scan once with a dictionary of remaining words of that length. Storage is linear in text length and request count.
