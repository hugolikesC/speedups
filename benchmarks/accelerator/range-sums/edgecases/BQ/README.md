# Reading the largest allowed range coefficient

Five examples reach eight in a bound column. The first writes the
multiplier directly. The next splits it across two products and one bare
index, with a parameter between them. The third repeats a bare index
eight times. These distinguish addition from overwriting a coefficient.

Two further examples reach eight in separate columns of the same row.
One also reaches the largest constant after substitution. The other
leaves gaps between active columns and uses all five loop indices in a
left-associated product.

The remaining cases put keyword fragments inside names, group a negative
literal over an empty range and preserve subtraction order inside a
product with a zero factor. The checker reads syntax only and compares
every tuple and leaf, including their exact types.
