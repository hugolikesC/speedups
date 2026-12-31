# Sweeping legal match starts

For a word of length m, a match in a request can start at l through r minus m inclusive. Group distinct requests by word and sort the boundaries l and r minus m plus one. Subtracting the counts before those boundaries gives each answer. A coverage counter lets the sweep skip unrequested gaps.

If no nonempty proper prefix equals a suffix, matches cannot overlap. Each segment can use the native byte count with m minus one extra bytes on the right. Otherwise the longest proper prefix matching a suffix determines the shortest possible gap p. Search resumes p bytes after a match. Verifying 32 copies of the final p bytes proves 32 more matches with no intervening starts. Prefix counts exclude verified starts at or beyond their cutoff.

Storage is linear in requests. Short windows can favor direct counting. Many distinct words spanning the whole input still require separate scans.
