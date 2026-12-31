# Counting overlapping matches by start position

For a word of length m, a match fits inside a request exactly when its start lies in `[l, r - m + 1)`. Shorter windows yield zero. Group requests by word and skip sorting for a single window.

Sweep sorted endpoints for repeated words. Save the running match count at each opening and subtract it at closing. Each covered start contributes at most once to the running count, even when matches overlap. Reset the count and matcher when a new group of overlapping windows begins.

Short searches compare slices directly. Shift-And tracks matching prefixes across internal boundaries in 64 bits. Heavy demand can trigger an index of two-byte or eight-byte fragments. Every match contains the chosen fragment at its known offset. Full word comparisons reject collisions between eight-byte tags.

Index construction adds setup work. Frequent fragments offer little filtering, and distinct words can still require separate scans.
