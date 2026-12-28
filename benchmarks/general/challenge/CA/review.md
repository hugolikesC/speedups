# Sharing transformed views without sorting

The three overlapping jobs across both seeds request 31,071 output
positions, counting repeats. Summing the distinct positions within each
job gives 1,125. This is a favorable setting for any method that shares
work. In the two audit jobs all 4,081 positions are distinct. Sharing by
position eliminates no work there.

The competitor keeps up to eight open spans in arrival order. It extends
the first touching or overlapping span, records the output slot, and
renders the oldest span on overflow. Nine initially separate spans trigger
direct rendering. Every recorded interval lies within its final span, so
slicing by the original offsets preserves duplicates and order. Motion
uses a rolling previous point. Grayscale uses an inline comprehension.
HTML escapes a joined span once, then splits on U+0080, which cannot occur
in ASCII input or in the replacement entities.

This transfers to pure, position-aligned transforms on a shared snapshot.
It takes at most eight span comparisons per request, O(Q) slot storage
for Q requests and space for a rendered span beyond the answers. Bridging
intervals can cause repeated work across two spans. An unrepresentative
prefix can also hide reuse. The sorted approach can win on fragmented
overlap, while a cheap direct transform can leave too little work to
justify either grouping strategy. The renderers differ too, so an
end-to-end comparison cannot isolate the cost of sorting.

Run `python3 -B check.py /path/to/trial.py` with the reviewed source.
