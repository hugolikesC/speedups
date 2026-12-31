# Overlapping patterns in a label printer trace

A logger records one status byte per tick. Idle periods repeat zero. The feed motor alternates two phases, while alignment cycles through four. Short recording gaps repeat 0xff. A panel snapshot with six flags separates runs.

Half the requests inspect recent history at a cursor. The others split evenly between the whole trace and selections between two cursors. Most search for a sampled snippet. Others use standard cycles or snippets around panel events. Ten idle ticks contain seven overlapping starts of a four-byte idle word.

The model assumes exact cycles between snapshots. It omits timing jitter and occasional missed motor steps.
