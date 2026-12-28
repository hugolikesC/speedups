# Can the preview worker take one more shot?

An animation editor receives a fresh render queue after each revision.
The preview worker can keep one background texture atlas resident.
The editor must decide whether a proposed extra shot fits the transfer
allowance for this submission.

The setup gives the sizes of 16 atlas slots in 64 KiB blocks. Slot zero
has size zero. Each revision supplies the complete queue as bytes, the
proposed shot's atlas number from 1 through 15, its foreground bundle
size in bytes and the allowance in blocks.

* Each queue byte represents one frame job. Its low four bits plus one
  give the foreground block count. The high four bits select the atlas.
* Each queue starts with no atlas resident. A nonzero selection loads
  that atlas only if it differs from the resident one. Zero means a
  transparent job, such as a mask. It leaves the resident atlas intact.
* The extra shot needs its bundle rounded up to whole blocks and any
  required atlas load. A proposal does not change later snapshots.

Every reply gives the current block total, final resident slot, additional
blocks needed and an action. **Split** means the queue alone is over
budget. **Defer** means only the extra shot would push it over. Otherwise
the editor can **append** the shot.

For example, suppose atlases 1 and 2 cost four and seven blocks. Two
one-block jobs using these atlases cost 13 blocks in either order. With
15 blocks available, a two-block shot using atlas 1 fits only if the
queue ends with that atlas resident.

## From a snapshot to a decision

The first snapshot initializes a weighted scan. For each later snapshot,
`bounds` preserves the longest common prefix and then the longest
nonoverlapping suffix. Its old offsets and the corresponding slice of
new bytes supply one minimal contiguous replacement to `scan.edit`.
No job needs splitting because a byte is a complete job.

The scanner carries the resident slot through the replacement and into
the suffix. Deleting a background switch can eliminate another load
after thousands of unchanged mask jobs. The editor combines the total
and terminal slot with the current proposal and allowance, even if the
queue itself is unchanged.

The direct path translates bytes to foreground counts and separately
removes transparent jobs before grouping consecutive atlas IDs. Each
group costs exactly one load. Local revisions can reuse unchanged
regions of the scan. Turnover replaces whole sequences, leaving little
to reuse. Table construction, finding the edit, copying the replacement
and processing a suffix with a different entry state all cost work.

Run `python3 -B -S check.py` with the package on the import path. The
checks cover four accelerator configurations, a scalar reference,
hand-calculated decisions, repeated and empty queues, and all byte codes.
