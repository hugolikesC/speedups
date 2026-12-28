# Checking a museum gallery display loop

Museum staff edit a catalogue that feeds a rotating gallery display. Each
autosave supplies the complete export as bytes. The display allows 12
seconds per exhibit card and four more seconds per line break within a
quoted label. Staff need to know whether the loop fits its time allowance.

The input pairs a limit in seconds with a tuple of successive snapshots.
Each nonempty record contains a gallery code, an exhibit code, a title
and a quoted caption. Line endings are LF or CRLF. Blank lines between
records are ignored. A doubled quote represents a literal quote. A final
record needs no trailing newline.

Each reply gives a decision and a duration in seconds. A loop exactly at
the limit is ready. A longer one needs to be split. An empty export takes
zero seconds. An open quote at the end gives `("finish label", None)`
because record boundaries are uncertain. This check assumes the catalogue
format and does not validate column counts or other CSV syntax.

## From snapshots to a decision

The direct version splits the snapshot at LF and tracks quote parity.
A physical line that begins inside a caption adds four seconds. A nonempty
line that begins outside a caption starts a new card.

The integrated version starts a weighted scan on the first snapshot.
For each subsequent snapshot, `bounds` finds the longest equal prefix
and then the longest disjoint equal suffix. Passing the remaining new
bytes and the old replacement offsets to `scan.edit` reconstructs the
current input with one minimal splice.

The scanner tracks whether it is between records, in a record or inside
quotes. The first byte of a record adds 12 seconds. Only LF inside quotes
adds four. Two consecutive quotes toggle the state twice. Deleting a
closing quote can therefore change the meaning of an untouched newline
later in the file. The scanner can reuse unchanged text when its incoming
state is known. The final state determines whether the duration is usable.

The local stream revises captions, changes line breaks and adds exhibits
to one gallery. One autosave catches an unfinished label. The turnover
stream opens full exports from different galleries. Comparing snapshots,
building the index and revisiting a suffix entered in a new state can
dominate the work when little text survives or the export is short.
