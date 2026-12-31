# Alignment error in a board test fixture

A fixture designer compares interchangeable probe plates with a lot of circuit boards under different seating conditions. Each row records horizontal and vertical measurements at two contacts 80 millimetres apart. Pad and probe coordinates use a common origin. Seating offsets move both pads together, with a small rotation shifting the ends in opposite directions.

The model combines n boards, one plate per sixteen boards and one seating observation per four boards, rounding up. All measurements use integer micrometres. Each combination contributes the squared distance from each seated pad to its probe. Dividing the total by twice the combination count gives mean squared error per contact.

The model weights combinations equally and ignores board flex and probe deflection.
