package expert

import (
	"math/big"
	"slices"
)

// Solve returns the extra review seconds for all candidate/reference pairs.
func Solve(left, right []Row) *big.Int {
	m, n := len(left), len(right)
	if m == 0 || n == 0 {
		return new(big.Int)
	}
	if m*n <= 128 {
		var extra int64
		for i := range left {
			x := left[i][3]
			for j := range right {
				if d := x - right[j][3]; d > 0 {
					extra += d
				}
			}
		}
		return big.NewInt(3 * extra)
	}

	a, b, candidates := bounds(left)
	c, d, references := bounds(right)
	if b <= c {
		return new(big.Int)
	}
	if a >= d {
		return big.NewInt(3 * (int64(n)*candidates - int64(m)*references))
	}
	if a == b {
		var extra int64
		for j := range right {
			if gap := a - right[j][3]; gap > 0 {
				extra += gap
			}
		}
		return big.NewInt(3 * int64(m) * extra)
	}
	if c == d {
		var extra int64
		for i := range left {
			if gap := left[i][3] - c; gap > 0 {
				extra += gap
			}
		}
		return big.NewInt(3 * int64(n) * extra)
	}

	base := min(a, c)
	width := int(max(b, d) - base + 1)
	if width <= 2*(m+n) {
		return big.NewInt(3 * compact(left, right, base, width))
	}
	return big.NewInt(3 * sparse(left, right, base))
}

func bounds(rows []Row) (lo, hi, sum int64) {
	lo, hi = rows[0][3], rows[0][3]
	for i := range rows {
		v := rows[i][3]
		lo = min(lo, v)
		hi = max(hi, v)
		sum += v
	}
	return
}

type bin struct {
	candidates, references uint16
}

// Count each side separately. Offsetting both sides leaves every gap unchanged.
func compact(left, right []Row, base int64, width int) int64 {
	var small [512]bin
	var bins []bin
	if width <= len(small) {
		bins = small[:width]
	} else {
		bins = make([]bin, width)
	}
	for i := range left {
		bins[left[i][3]-base].candidates++
	}
	for j := range right {
		bins[right[j][3]-base].references++
	}
	var count, sum, total int64
	for x, b := range bins {
		total += int64(b.candidates) * (int64(x)*count - sum)
		count += int64(b.references)
		sum += int64(x) * int64(b.references)
	}
	return total
}

func sameLengths(left, right []Row) bool {
	if len(left) != len(right) {
		return false
	}
	for i := range left {
		if left[i][3] != right[i][3] {
			return false
		}
	}
	return true
}

// Even tags denote candidates, odd tags references. Ordering ties either
// way is safe because each tied pair adds zero.
func sparse(left, right []Row, base int64) int64 {
	same := sameLengths(left, right)
	n := len(left)
	if !same {
		n += len(right)
	}
	var small [512]uint32
	var keys, scratch []uint32
	if n <= len(small) {
		keys = small[:n]
	} else {
		buf := make([]uint32, 2*n)
		keys, scratch = buf[:n], buf[n:]
	}
	for i := range left {
		keys[i] = uint32(left[i][3]-base) << 1
	}
	if !same {
		for i := range right {
			keys[len(left)+i] = uint32(right[i][3]-base)<<1 | 1
		}
	}
	if scratch == nil {
		slices.Sort(keys)
	} else {
		radix(keys, scratch)
	}

	var total int64
	if same {
		// At rank i there are i earlier and n-1-i later positions.
		// Equal lengths cancel regardless of their order within a tie.
		for i, k := range keys {
			total += int64(2*i+1-n) * int64(k>>1)
		}
		return total
	}
	var count, sum int64
	for _, k := range keys {
		x := int64(k >> 1)
		if k&1 == 0 {
			total += x*count - sum
		} else {
			count++
			sum += x
		}
	}
	return total
}

// A shifted line count fits 21 bits. Stable distribution by the low 10
// then high 11 bits ignores the side tag. Both histograms fit in uint16
// even when all 32,768 records share a digit.
func radix(keys, scratch []uint32) {
	var low [1024]uint16
	var high [2048]uint16
	for _, k := range keys {
		low[k>>1&1023]++
		high[k>>11]++
	}
	starts(low[:])
	starts(high[:])
	for _, k := range keys {
		i := k >> 1 & 1023
		scratch[low[i]] = k
		low[i]++
	}
	for _, k := range scratch {
		i := k >> 11
		keys[high[i]] = k
		high[i]++
	}
}

func starts(counts []uint16) {
	var next uint16
	for i, count := range counts {
		counts[i] = next
		next += count
	}
}
