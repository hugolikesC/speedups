# Bulk expansion from sampled keys

Both stages can share work. A stride and a contiguous strip at the end
sample pairs at every possible distance. If all sampled keys differ, the
stage maps directly. A single sampled key needs a full count before its
answer can fill the batch.

Heavy repetition suggests the sample may contain every key. The algorithm
evaluates those keys once and uses Python's itemgetter to retrieve the
answers in input order. If a key is missing, it builds the full dictionary,
removes keys already evaluated and computes just the remainder before
retrying. With weaker evidence it builds the full dictionary up front.
Small groups use ordinary dictionary lookups.

One duplicate in the final strip among otherwise distinct records can
trigger a full dictionary build without saving any calls. Holding all
prepared values also costs memory compared with a streaming map.
