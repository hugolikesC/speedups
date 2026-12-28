# Routing park inventory by maintenance district

A parks department routes each amenity in an inventory export to the district responsible for it. The tag P47-BL-000001 identifies district P, park 47, a bollard and its serial number. The routing column for that row is the single letter P. Repeated rows keep their positions so the column can be attached to the original export.

Tags are printable ASCII strings. The first field contains one district letter from A through P and a two-digit park number from 01 through 64. The next field identifies a bench, table, light, sign, rack, fountain, shelter or bollard. The final field is a six-digit serial from 000001 through 131072. The input contract guarantees valid tags.

The generator splits a number into 16 districts, 64 parks per district, eight kinds and 131072 serials per kind. These choices encode exactly 2 to the power of 30 distinct tags. The seed selects the starting number. The stride 7919 is odd, so it shares no factor with the size of the space and the sequence visits every number before repeating.

The ordinary conversion reads character zero. The batch implementation creates one positional getter inside the call and maps it over the original strings. Both use the same indexing rule. No parsing, sorting or duplicate table is needed. An empty input yields an empty tuple.

The getter incurs setup even for one row and still visits every duplicate. A short batch may favor a simple loop. If district codes become variable in length, both versions will need a different extraction rule.
