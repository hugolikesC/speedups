# Clip duration errors without visiting every pair

The archive has n equally spaced cue marks. Each interval gains the same signed drift d in microseconds after migration. A clip from mark j to mark i therefore contributes d² times (i − j)² to the total squared error.

Every distinct pair occurs once. Summing over both orders doubles the total, and pairing each mark with itself adds zero. Expanding the square and halving gives n times the sum of squared indices minus the square of their sum. Substituting the ordinary sums for indices zero through n − 1 gives n²(n² − 1)/12. One of n and its neighbours supplies a factor of three. Either n² or the product of its neighbours supplies a factor of four.

The specialist reads n from the outer bound and d from the first factor. It needs a fixed number of integer operations and no table. Larger integers still cost more. Missing clips or varying drift would invalidate the reduction.
