# Reading list accession codes

A shared reading list refers to library holdings by branch, medium and accession number. Local exports use mixed case. The catalogue expects an uppercase ASCII code for each entry. A code such as central/Map-00000000020001 becomes CENTRAL/MAP-00000000020001. Separators and leading zeros stay intact. The import preserves order and repeated entries.

The synthetic inputs use a 14-digit serial. Each seed starts its own block of 10,000 serials, so the requested 8,192 records fit without collisions. The batch operation accepts arbitrary mixtures of codes and uses no information about serials, seed or order. It assumes printable ASCII bytes and a catalogue where letter case has no meaning.

The ordinary conversion calls the uppercase method on one code. The batch path maps the same built-in method directly, avoiding a Python wrapper per entry and a dictionary of all codes. For at least 16 entries it also tests whether the first, middle and last codes agree. Only a full count confirming that every code matches permits repeating one immutable uppercase result.

A nonuniform list can pass the three preliminary comparisons and pay for a fruitless count. Lists with several recurring codes still convert every position, so grouping distinct codes could save work there. The batch retains no state between calls.
