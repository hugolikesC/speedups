# Photo library review counts

A dashboard displays separate histograms of star ratings and color labels for the currently visible photos. Each full snapshot stores two bytes per photo, rating first and color second. Zero means unrated or unlabeled. Codes 1–5 denote stars or one of five label colors. Codes 6–255 share an unsupported bin in each histogram.

## Traffic

Each seed opens five synthetic shoots of 3,400–6,500 photos each. For each shoot the dashboard receives four complete snapshots.

1. Open the shoot with its imported ratings and labels.
2. Review the images and replace ratings in bulk.
3. Assign color labels for editing and delivery queues.
4. Show only photos with four or five stars, retaining their order.

Switching shoots replaces the collection outright four times. Each input contains just the current bytes. There are no file identifiers, change lists or column boundaries supplied by the caller.

## Summary and merging

`scan(data)` returns the byte length, seven rating counts, seven color counts and the final raw byte, or None for the last field of an empty input. Only complete pairs contribute. The three bytes 5, 3, 2 count one five-star photo with color 3. Appending the byte 1 adds a two-star photo with color 1.

An even-length left fragment preserves alignment, so `merge` adds corresponding bins. An odd-length left fragment ends in a pending rating. With a nonempty right fragment, count that rating and swap the roles of the right histograms. If the right length is odd, its pending byte now completes a color. If it is even, its last color would become an unmatched rating, so remove that contribution. This is why even-length summaries also retain the last byte. Empty fragments act as identities. These rules describe the complete pairs in concatenation, so every grouping gives the same result.

## Online implementation

Each `special()` instance separates complete pairs into columns on every update. It retains only the latest two columns and their immutable counts. Equal columns reuse their counts after an exact byte comparison. A changed column gets six native byte counts, with the unsupported count obtained by subtraction. Each snapshot supplies its own final byte, including when only an unmatched rating changes.

Column extraction takes linear work and temporary space. With both columns replaced, equality checks add work and both histograms must be rebuilt. The two histograms describe marginal counts only. They cannot answer how many five-star photos carry a particular color.

Run `python3 -B check.py` with Python 3.10 or later for independent record-by-record checks, arbitrary binary splits, both merge groupings and retained results.
