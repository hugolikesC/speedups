# Resolution choices for an aerial map archive

Crewed survey aircraft photograph parallel strips in alternating directions. The archive groups tiles into map sheets. Each export job requests consecutive tiles in survey order. Overlapping jobs can request the same tile, and some tiles receive no orders.

Each order line joins one tile and its flight. The camera’s native centimetres per pixel identify a profile with up to four resolutions and three encodings. The destination supplies up to three replica sites. Every encoding supports every listed resolution. These independent choices give at most 36 combinations per line, or 294,912 for the largest input.

The count includes every configured route per sheet. Signed tile revisions add or withdraw copies. Order quantities multiply those changes. A held flight or offline replica contributes zero to the weighted total. The model assumes regular coverage and ignores clouds, storage constraints and format restrictions by destination.
