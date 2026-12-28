# Venue-local sports fixture boards

A federation receives fixtures in UTC. Each venue supplies its offset in minutes for that game. The board shows the local weekday, date and start time, followed by the league, court and matchup.

For example, `2024-02-29T20:45Z|+330|L041|T05|T12|C03` becomes `Fri 2024-03-01 02:15 | L041 C03 | T05 v T12`. The five-and-a-half-hour adjustment crosses midnight. The local date determines the weekday.

## Feed format

Each printable ASCII record has six fields separated by vertical bars. The UTC timestamp has minute precision and ends in Z. The offset has a sign and three digits. League codes have three digits after L. Home and away team codes have two digits after T, and the court has two digits after C. Team numbers are local to each league. The supplied offset already accounts for any seasonal clock change.

The synthetic schedule covers eight weekly rounds in 128 leagues. Each league has eight courts and sixteen teams. One team stays fixed in the pairing scheme while the other fifteen rotate. The league, round date and court identify each of the 8192 games uniquely. The seed changes the starting week, league order and rotation according to integer arithmetic.

## Sharing calculations in one batch

The ordinary conversion splits each record and computes its local start. The batch version groups identical records in insertion order. Many different matches also share their first 22 characters, which specify both the UTC timestamp and the offset. Those matches share one formatted heading. The remaining fields come from fixed positions. Two venues with identical UTC times but different offsets get separate headings.

For distinct inputs, dictionary order gives the requested lines directly. Otherwise a lookup for each original record restores duplicates in place. An all-identical batch needs just one conversion. All tables belong to the current call.

With ordinary dictionary costs, the work is linear in the batch length and time conversion runs once per distinct heading key. Temporary tables grow with distinct records and start keys. Short batches and schedules with different starts for nearly every game may lose to direct conversion. A variable-width feed would require different parsing.
