# Registration spread in folded book sections

A bindery checks the alignment of the folded sections of a book, called signatures. A printed cross on each signature shows how far the print has shifted relative to the fold. A calibration model assigns a steady shift along the fold and a sideways shift that changes by a fixed amount between successive feeds. Both use whole micrometres.

For each signature, compare its cross with every earlier cross. Add the squared distances in square micrometres. Each unordered pair counts once. Dividing the total by the number of pairs would give the mean squared separation for comparing runs of different sizes.

An identical displacement of every cross leaves the score unchanged. The score measures variation within a run. Absolute placement against a target and random feed errors require separate checks.
