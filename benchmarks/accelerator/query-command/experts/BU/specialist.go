// Package expert sums positive differences between incoming link counts.
package expert

import (
	"math/big"
	"sort"
)

const localLevels = 256

func extent(rows []Row) (int64, int64) {
	low, high := rows[0][3], rows[0][3]
	for i := 1; i < len(rows); i++ {
		v := rows[i][3]
		if v < low {
			low = v
		} else if v > high {
			high = v
		}
	}
	return low, high
}

// The entry for x starts as its frequency and ends as the sum of all
// positive gaps x-y against the lower table. The increase from x to x+1
// is exactly the number of lower counts at or below x.
func compact(upper, lower []Row, sign, low, high int64) int64 {
	var total int64
	if low == high {
		for i := range upper {
			if d := sign*upper[i][3] - low; d > 0 {
				total += d
			}
		}
		return total * int64(len(lower))
	}

	width := int(high-low) + 1
	var local [localLevels]int64
	gaps := local[:]
	if width > localLevels {
		gaps = make([]int64, width)
	} else {
		gaps = gaps[:width]
	}
	for i := range lower {
		gaps[sign*lower[i][3]-low]++
	}
	var slope, gap int64
	for j, copies := range gaps {
		gaps[j] = gap
		slope += copies
		gap += slope
	}
	last := gaps[width-1]
	for i := range upper {
		x := sign * upper[i][3]
		if x > high {
			total += last + (x-high)*slope
		} else if x > low {
			total += gaps[x-low]
		}
	}
	return total
}

const (
	bias      = 1000000
	digitBits = 11
	radix     = 1 << digitBits
)

// Tags fit in 22 bits. Prefix positions and final cursors fit in uint16
// because there are at most 32768 tags across both tables.
func radixOrder(tags []int) {
	var low, high [radix]uint16
	for _, tag := range tags {
		low[tag&(radix-1)]++
		high[tag>>digitBits]++
	}
	var a, b uint16
	for i := 0; i < radix; i++ {
		low[i], a = a, a+low[i]
		high[i], b = b, b+high[i]
	}
	scratch := make([]int, len(tags))
	for _, tag := range tags {
		digit := tag & (radix - 1)
		scratch[low[digit]] = tag
		low[digit]++
	}
	for _, tag := range scratch {
		digit := tag >> digitBits
		tags[high[digit]] = tag
		high[digit]++
	}
}

// Even tags precede odd tags at a tie. Only strictly smaller right rows
// enter a left row's prefix. The constant shift cancels in every gap.
func sparse(left, right []Row) int64 {
	tags := make([]int, len(left)+len(right))
	for i := range left {
		tags[i] = 2 * int(left[i][3]+bias)
	}
	for i := range right {
		tags[len(left)+i] = 2*int(right[i][3]+bias) + 1
	}
	if len(tags) < radix {
		sort.Ints(tags)
	} else {
		radixOrder(tags)
	}
	var count, sum, total int64
	for _, tag := range tags {
		level := int64(tag >> 1)
		if tag&1 == 0 {
			total += count*level - sum
		} else {
			count++
			sum += level
		}
	}
	return total
}

// Solve returns a fresh exact sum. At most 2^28 pairs can contribute,
// each by at most 2000000, so the entire sum fits in signed int64.
func Solve(left, right []Row) *big.Int {
	if len(left) == 0 || len(right) == 0 {
		return new(big.Int)
	}
	limit := len(left) + len(right)
	if limit < localLevels {
		limit = localLevels
	}
	rmin, rmax := extent(right)
	if rmax-rmin < int64(limit) {
		return big.NewInt(compact(left, right, 1, rmin, rmax))
	}
	lmin, lmax := extent(left)
	if lmax <= rmin {
		return new(big.Int)
	}
	if lmin >= rmax {
		var ls, rs int64
		for i := range left {
			ls += left[i][3]
		}
		for i := range right {
			rs += right[i][3]
		}
		return big.NewInt(ls*int64(len(right)) - rs*int64(len(left)))
	}
	if lmax-lmin < int64(limit) {
		// Swapping and negating preserves the directed gap.
		return big.NewInt(compact(right, left, -1, -lmax, -lmin))
	}
	return big.NewInt(sparse(left, right))
}
