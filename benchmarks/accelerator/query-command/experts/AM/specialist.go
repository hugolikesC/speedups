package expert

import "math/big"

const maxSigned = int64(1<<63 - 1)

type moments struct {
	count, sum, squares int64
}

// Contributions are nonnegative, so a single upper check protects each add.
type accumulator struct {
	pending int64
	total   big.Int
}

func (a *accumulator) flush() {
	if a.pending != 0 {
		if a.total.Sign() == 0 {
			a.total.SetInt64(a.pending)
		} else {
			var piece big.Int
			a.total.Add(&a.total, piece.SetInt64(a.pending))
		}
		a.pending = 0
	}
}

func (a *accumulator) add(x int64) {
	if a.pending > maxSigned-x {
		a.flush()
	}
	a.pending += x
}

// Equal projections give twice the sum over unordered pairs. For a group
// of size c, Cauchy-Schwarz bounds sum^2 by c*squares, even for signed widths.
func selfSum(groups []moments) *big.Int {
	var result accumulator
	for _, group := range groups {
		if group.count < 2 {
			continue
		}
		if group.squares <= maxSigned/group.count {
			result.add(group.count*group.squares - group.sum*group.sum)
		} else {
			var a, b big.Int
			a.SetInt64(group.count)
			a.Mul(&a, b.SetInt64(group.squares))
			b.SetInt64(group.sum)
			b.Mul(&b, &b)
			result.total.Add(&result.total, a.Sub(&a, &b))
		}
	}
	result.flush()
	return result.total.Lsh(&result.total, 1)
}

// Solve sums squared width differences for all equal-depth pairs. The
// arguments retain their original order and may share storage.
func Solve(left, right []Row) *big.Int {
	if len(left) == 0 || len(right) == 0 {
		return new(big.Int)
	}
	// Symmetry lets the smaller side supply the moments.
	build, probe := left, right
	if len(right) < len(left) {
		build, probe = right, left
	}
	low, high := build[0][2], build[0][2]
	identical := len(left) == len(right)
	for i := range build {
		k := build[i][2]
		if k < low {
			low = k
		}
		if k > high {
			high = k
		}
		if identical && (k != probe[i][2] || build[i][3] != probe[i][3]) {
			identical = false
		}
	}

	// Compact ranges use offsets. Sparse ranges use one-based dictionary
	// ranks so that a missing key has no corresponding group.
	var local [32]moments
	var rank map[int64]int
	size := int(high - low + 1)
	if size > len(local) && size > 2*len(build) {
		size = len(build)
		rank = make(map[int64]int)
	}
	var groups []moments
	if size <= len(local) {
		groups = local[:size]
	} else {
		groups = make([]moments, size)
	}
	for i := range build {
		key, width := build[i][2], build[i][3]
		index := int(key - low)
		if rank != nil {
			id := rank[key]
			if id == 0 {
				id = len(rank) + 1
				rank[key] = id
			}
			index = id - 1
		}
		g := &groups[index]
		g.count++
		g.sum += width
		g.squares += width * width
	}
	if identical {
		if rank != nil {
			groups = groups[:len(rank)]
		}
		return selfSum(groups)
	}

	var result accumulator
	for i := range probe {
		key, width := probe[i][2], probe[i][3]
		index := int(key - low)
		if rank != nil {
			index = rank[key] - 1
		}
		if index < 0 || index >= len(groups) {
			continue
		}
		g := &groups[index]
		result.add(g.squares + width*(g.count*width-2*g.sum))
	}
	result.flush()
	return &result.total
}
