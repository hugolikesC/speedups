package expert

import "math/big"

const countBits = 15
const countUnit int64 = 1 << countBits

// The middle ID is field 1 for incoming links and field 0 for outgoing
// links. Only the incoming link contributes the middle document's bytes.
func linkBytes(row *Row, middle int) int64 {
	if middle == 1 {
		return row[2] + row[3]
	}
	return row[3]
}

// A group is sum*32768 + count. Count cannot exceed 16384, so a signed
// arithmetic shift recovers the sum even when it is negative.
func bundleBytes(group, other int64) int64 {
	return (group >> countBits) + (group&(countUnit-1))*other
}

// Stop scanning as soon as the key span exceeds two slots per link.
func compactRange(rows []Row, field int) (int64, int64) {
	low := rows[0][field]
	high := low
	limit := 2 * int64(len(rows))
	for i := 1; i < len(rows); i++ {
		key := rows[i][field]
		if key < low {
			low = key
		} else if key > high {
			high = key
		}
		if high-low >= limit {
			return 0, 0
		}
	}
	return low, high - low + 1
}

// Solve returns the bytes in all two-link bundles, including duplicates.
func Solve(left, right []Row) *big.Int {
	if len(left) == 0 || len(right) == 0 {
		return new(big.Int)
	}
	var total int64
	if len(left)*len(right) <= 32 {
		for i := range left {
			for j := range right {
				if left[i][1] == right[j][0] {
					total += left[i][2] + left[i][3] + right[j][3]
				}
			}
		}
		return big.NewInt(total)
	}

	indexed, probes, key := right, left, 0
	if len(left) < len(right) {
		indexed, probes, key = left, right, 1
	}
	other := 1 - key
	low, width := compactRange(indexed, key)
	if width > 0 {
		var local [32]int64
		var groups []int64
		if width <= int64(len(local)) {
			groups = local[:width]
		} else {
			groups = make([]int64, width)
		}
		for i := range indexed {
			r := &indexed[i]
			groups[r[key]-low] += linkBytes(r, key)*countUnit + 1
		}
		for i := range probes {
			r := &probes[i]
			pos := r[other] - low
			if pos >= 0 && pos < width {
				total += bundleBytes(groups[pos], linkBytes(r, other))
			}
		}
	} else {
		groups := make(map[int64]int64, len(indexed))
		for i := range indexed {
			r := &indexed[i]
			groups[r[key]] += linkBytes(r, key)*countUnit + 1
		}
		for i := range probes {
			r := &probes[i]
			total += bundleBytes(groups[r[other]], linkBytes(r, other))
		}
	}
	return big.NewInt(total)
}
