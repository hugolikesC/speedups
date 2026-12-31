# Placing a stepped mosaic strip

A gantry lays a repeating strip of rectangular tiles. Rows narrow by one tile
at a time and then widen again. Moving each edge by half the horizontal pitch
staggers the joints. The catalogue includes grout allowance in both pitches.

The state gives the first and last tile centre positions along the horizontal
axis, their common vertical coordinate and cumulative head travel. All four
quantities use millimetres. One tick completes a row and moves the head to
the next starting centre. The endpoints exchange roles with opposite signed
shifts. Travel includes the span between centres, a vertical move and the
horizontal jog.

Every period restores both endpoints. Height and travel gain fixed amounts
per period, so even repeated affine transformations grow at most linearly.
The model assumes an uninterrupted strip with square turns. It excludes
pickup travel, acceleration and the trip back to a parking position.
