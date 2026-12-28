# Printing signs for a public garden exhibit trail

The garden has a small sign rail at every exhibit and a fixed number of taller freestanding panels. The print desk assigns all the panels to the stations with the least room for their signs. Each revision produces the complete ordered print list for those panels.

## Input and output

A job is `(panel_count, frames)`. The first frame supplies one record for every station numbered from zero. Later frames replace any subset, with at most one record per station. A record is `(station, rail_rows, title, notice)`. The number of panels is between one and the station count. Rail heights are positive whole rows.

A title uses one row. The notice wraps greedily at word boundaries in a fixed 24-column font. Use printable ASCII, a one-line title of at most 24 characters and a nonempty notice with single spaces between words of at most 24 characters each.

Pressure equals the total printed rows minus the rail height. Positive values count missing rows and negative values indicate spare room. Higher pressure wins, with earlier station numbers first on ties. Each winning job contains `(station, pressure, title, notice_lines)`. Two stations can receive identical signs and still occupy separate places in the print list.

## Reusing work

The map key is the notice alone. Wrapping depends only on that text, so different exhibits can share lines even when their rail heights and titles differ. Each station gets its own pressure from the mapped lines and its own height. The first batch initializes the ranking in station order. Later batches send absolute replacements for changed pressures. A revised title or new wording can leave pressure unchanged, so the print desk always replaces the edited card before looking up the winning stations.

The ordinary Python path keeps a job-local cache of wrapped notices and sorts the current cards afresh after each batch. The integrated path can reuse both layouts and the ranking. The local stream rotates a small set of visitor notices at a few stations each day. The turnover stream revises much of the trail with new combinations of directions and event details. With short notices or large edits, projecting keys, building replacement batches and maintaining a ranking can cost more than sorting the cards. The ordinary cache can retain every distinct notice in a job.
