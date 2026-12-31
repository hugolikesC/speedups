# Counting overlapping byte patterns with rare prefixes and suffixes

A word of length `m` fits at starts from `l` through `r - m`. For example, `aa` occurs three times in `aaaa`. Direct searches advance one byte after a hit. If the first byte occurs only once in the word, overlap is impossible and ordinary counting suffices.

Repeated windows can share a sorted list of starts. For many broad searches, build position lists for requested prefixes and suffixes. Choose the shorter list for each word. Every true match contains that anchor at a fixed offset. Check the entire candidate against words sharing the same length, anchor and offset. Each list stays ordered, so two binary searches give the count.

Crowded groups can try wider anchors. An exact periodicity check also allows counting whole cycles and partial cycles. Storage is linear. Frequent anchors in nearly periodic text can still require many comparisons, and narrow windows may favor direct searches.
