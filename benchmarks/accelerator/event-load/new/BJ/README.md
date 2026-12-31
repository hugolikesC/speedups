# Ink demand across a sheet of labels

A production artist wants to know how many columns of a label sheet require each amount of ink. A tick is one pixel column. Each separation contributes its tint percentage times the number of covered rows. One hundred units represent one fully inked pixel on one plate. The histogram includes blank columns.

Horizontal bands contain two to six labels where space permits. Heights and margins vary. A swatch supplies up to four overlapping color separations. Some share boundaries and others have narrower edges. A white caption removes a rectangle from every participating plate, recorded as a negative contribution inside its fill. The generator counts fills and removals separately and can finish with a single plate.

The estimate uses nominal coverage and omits color blending, dot gain and physical ink spread. The dense reference is for small widths. Extremely wide sheets exercise integer coordinates.
