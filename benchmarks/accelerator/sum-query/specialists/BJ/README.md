# Pricing workshop supplies in one pass per input

The fixed query charges each booking for every rule whose threshold is at most its attendance. A rule selects contents by pack type. Its copies and the booking's session count multiply each item's units and price. All fields are signed integers. Rows can arrive in any order and repeat.

First sum units times price within each pack type. Multiply each rule by that price and add the result at its threshold. Distributivity preserves duplicate rows and cancellations. Each threshold now contributes its amount times the sum of sessions at or above it.

For a narrow threshold range, count sessions in descending attendance bins. Cap attendance at the highest threshold and skip values below the lowest. A cumulative sum includes ties. The array spans at most a quarter of the booking count.

Otherwise group sessions by attendance and sort the smaller of the two key sets. Binary search the corresponding inclusive prefix or suffix sums. With N rows and K keys on the smaller side, dictionary operations give expected O(N log(K + 2)) time and linear space. Dense processing takes expected linear time.
