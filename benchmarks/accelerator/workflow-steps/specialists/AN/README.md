# Counting ticks on a lighting drum

Each scene stores its circular track first, followed by up to three opening strips. Labels increase along a strip until its last cue jumps into the ring. A forward ring closes on its first label. A reverse ring begins by jumping to its highest label. Rings with one or two cues work in either direction.

For a large batch the specialist scans these blocks once. Every cue in a block shares its description. Prefix sums give the signed energy of an opening strip or part of a turn. Integer division gives the full turns and final position. Reverse motion uses prefix boundaries one past each endpoint because a tick charges the departing cue.

Short previews can run directly. Sparse requests inspect only their own scenes, each bounded by 528 cues. Total work is linear in table and request sizes. Interleaving labels from different tracks would invalidate the block scan.
