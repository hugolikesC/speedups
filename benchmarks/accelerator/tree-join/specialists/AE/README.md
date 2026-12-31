# Weekly observation totals by habitat

This solver uses the aquarium schema. Group root records and open days by habitat, and observation rounds by species. Each movement contributes the number of matching rounds and its signed change times their combined weight.

Build a dictionary from tank ID to habitat accumulator using only unit-weight tanks with active habitats. If the dictionary has as many entries as tank rows, every tank passed the filter and every ID is unique. Movements can update habitats directly. Otherwise collect by tank first and apply every applicable tank row separately.

Both movement lookups precede any update. After the first missing key, skip that movement and check remaining lookups explicitly. Multiply counts and weighted sums separately across independent choices. A zero total still counts as a match. Repeated tank IDs require an extra pass and storage for distinct active tanks.
