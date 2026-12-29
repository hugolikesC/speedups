# Gathering two-stage results by key

Batches below 32 use direct mapping. Larger stages sample both ends
and evenly spaced interior positions. Sample size grows with the square
root of the stage length. Three duplicate observations trigger a full
dictionary. Shortened stages below 32 can be checked in full. Keep the
dictionary only when at least one eighth of positions repeat.

Dictionary insertion order gives one argument per distinct key.
The mapper prepares those arguments, then checks the intermediate
values for another opportunity to share work. It updates dictionary
values in bulk and uses itemgetter to restore positions in reverse
stage order. A uniform group needs only one answer.

This can save conversions when distinct records share a category.
Setup and storage are linear under ordinary hashing. Four identical
leading rows followed by thousands of unique rows can trigger an
expensive dictionary that gets discarded. Repeats between sample
positions may also go undetected.
