# Long shared suffixes in catalogue fields

I found no defect by inspection of `native/text/BQ/candidate.rs`. I did not run Rust. One shared scan can replace repeated searches. Each hit records only the longest matching word. Its terminal ancestors are exactly the shorter matching suffixes, so subtree counts include every overlap. For length m, subtracting counts through exclusive end l + m − 1 from counts through r excludes boundary crossings.

At n = 4,096 the example checks 1,024 recent accession fields against one 80-byte record. Each field has a unique four-digit number followed by 60 shared bytes. Only the final request matches. BQ sees 17 possible starts per field, or 17,408 in total, above its cutoff of 160. Every prefix of length 4 through 64 distinguishes all fields. Counting distinct prefixes plus the root in Python gave 62,581 forward states and 2,195 reversed states. A rival indexing the 17 four-byte prefixes needs 1,024 probes and one full comparison.

When sampled suffixes share more bytes than prefixes, try reversing every word and scanning backwards. Map each window to [N − r, N − l) for data length N. Mirroring preserves every match. Reversal leaves the capacity reservation unchanged. Sorting can repeatedly compare 60 shared bytes, and a misleading sample can sacrifice prefix sharing.
