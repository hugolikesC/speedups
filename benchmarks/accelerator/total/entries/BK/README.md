# Gathering repeated results by position

The mapper samples both ends of the input and retains a prefix of actual preparation results. Each stage uses direct mapping when its sample contains fewer than two repeats.

If the sample has few distinct keys, the mapper computes their answers and tries one dictionary lookup per position with `itemgetter`. A missing key triggers calculation of only the unseen keys before retrying. The lookup itself runs no callback.

For other repeated keys, `setdefault` receives the current dictionary length as its default. First occurrences get consecutive positions in insertion order. Repeats get the same positions. One calculation per distinct key supplies a tuple for indexed selection, even for large or false-valued results.

Storage is linear. Repeated keys at both ends hiding an otherwise unique middle can force a failed lookup and a large table while saving little work.
