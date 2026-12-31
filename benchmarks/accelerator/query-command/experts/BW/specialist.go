// Package expert scores differences in heading density across folders.
package expert

import (
	"math/big"
	"math/bits"
)

// Each sum has magnitude at most 16384 * 1000000^2, below 2^54.
type moments struct {
	hh, hn, nn int64
	count      int
}

func (s *moments) add(row *Row) {
	h, n := row[2], row[3]
	s.hh += h * h
	s.hn += h * n
	s.nn += n * n
	s.count++
}

func (s *moments) merge(v *moments) {
	s.hh += v.hh
	s.hn += v.hn
	s.nn += v.nn
	s.count += v.count
}

func total(groups []moments) (s moments) {
	for i := range groups {
		s.merge(&groups[i])
	}
	return s
}

// Ordered snapshots need no folder index. Singleton runs contribute
// only to the global moments because their own determinant is zero.
func orderedSnapshot(rows []Row, runs int) *big.Int {
	var all moments
	capacity := len(rows) - runs
	if capacity > runs {
		capacity = runs
	}
	repeated := make([]moments, 0, capacity)
	for i := 0; i < len(rows); {
		key := rows[i][1]
		if i+1 == len(rows) || rows[i+1][1] != key {
			all.add(&rows[i])
			i++
			continue
		}
		var group moments
		for i < len(rows) && rows[i][1] == key {
			group.add(&rows[i])
			i++
		}
		all.merge(&group)
		repeated = append(repeated, group)
	}
	return selfSum(all, repeated)
}

// Solve takes sections first and sections2 second. Reversing the local
// indexing direction only negates the difference before squaring.
func Solve(left, right []Row) *big.Int {
	if len(left) == 0 || len(right) == 0 {
		return new(big.Int)
	}
	small, large := left, right
	if len(small) > len(large) {
		small, large = right, left
	}

	// Count runs to bound the number of distinct labels in the sparse
	// representation. Only fields used by the expression need agree.
	same := len(small) == len(large)
	lo, hi := small[0][1], small[0][1]
	runs := 1
	var rising, falling bool
	for i := range small {
		key := small[i][1]
		if key < lo {
			lo = key
		}
		if key > hi {
			hi = key
		}
		if i != 0 && small[i-1][1] != key {
			runs++
			if same && !(rising && falling) {
				if small[i-1][1] < key {
					rising = true
				} else {
					falling = true
				}
			}
		}
		if same && (key != large[i][1] || small[i][2] != large[i][2] || small[i][3] != large[i][3]) {
			same = false
		}
	}
	if lo == hi {
		if same {
			return new(big.Int)
		}
		var a, b moments
		for i := range large {
			if large[i][1] != lo {
				b.add(&large[i])
			}
		}
		if b.count == 0 {
			return new(big.Int)
		}
		for i := range small {
			a.add(&small[i])
		}
		return crossSum(a, b, nil, nil)
	}
	if same && !(rising && falling) {
		return orderedSnapshot(small, runs)
	}

	// Bucket zero collects all unindexed right-side keys. Its left
	// moments stay zero, so they never incur an equal-folder deduction.
	var a, b []moments
	span := hi - lo + 1
	if span <= int64(len(small)) || span <= 8 {
		a = make([]moments, span+1)
		for i := range small {
			a[1+small[i][1]-lo].add(&small[i])
		}
		if !same {
			b = make([]moments, len(a))
			for i := range large {
				key := large[i][1]
				index := int64(0)
				if lo <= key && key <= hi {
					index = 1 + key - lo
				}
				b[index].add(&large[i])
			}
		}
	} else {
		ids := make(map[int64]int, runs)
		a = make([]moments, 1, runs+1)
		index := 0
		for i := range small {
			key := small[i][1]
			if i == 0 || key != small[i-1][1] {
				index = ids[key]
				if index == 0 {
					index = len(a)
					ids[key] = index
					a = append(a, moments{})
				}
			}
			a[index].add(&small[i])
		}
		if !same {
			b = make([]moments, len(a))
			for i := range large {
				key := large[i][1]
				if i == 0 || key != large[i-1][1] {
					index = ids[key]
				}
				b[index].add(&large[i])
			}
		}
	}
	if same {
		return selfSum(total(a), a)
	}
	return crossSum(total(a), total(b), a, b)
}

// If X = a.hh*b.nn and Y = a.nn*b.hh, then
// 2*abs(a.hn*b.hn) <= X+Y by summing 2*abs(u*v) <= u*u+v*v
// over row pairs. Bound X and Y by their bit lengths before multiplying.
// A successful check for both tables covers every pair of subgroups.
func fitsCross(a, b moments) bool {
	return bits.Len64(uint64(a.hh))+bits.Len64(uint64(b.nn)) <= 61 &&
		bits.Len64(uint64(a.nn))+bits.Len64(uint64(b.hh)) <= 61
}

func cross(a, b moments) int64 {
	return a.hh*b.nn + a.nn*b.hh - 2*a.hn*b.hn
}

// For identical tables the score before folder exclusions is twice the
// determinant. The square of hn never exceeds hh*nn.
func fitsDet(a moments) bool {
	return bits.Len64(uint64(a.hh))+bits.Len64(uint64(a.nn)) <= 62
}

func det(a moments) int64 {
	return a.hh*a.nn - a.hn*a.hn
}

// Keep wide products in reusable, independent big.Int receivers.
type wide struct {
	x, y, term, adjustment big.Int
	pending                int64
}

func (w *wide) mul(z *big.Int, x, y int64) {
	z.Mul(w.x.SetInt64(x), w.y.SetInt64(y))
}

func (w *wide) cross(z *big.Int, a, b moments) {
	w.mul(z, a.hh, b.nn)
	w.mul(&w.term, a.nn, b.hh)
	z.Add(z, &w.term)
	w.mul(&w.term, 2*a.hn, b.hn)
	z.Sub(z, &w.term)
}

func (w *wide) det(z *big.Int, a moments) {
	w.mul(z, a.hh, a.nn)
	w.mul(&w.term, a.hn, a.hn)
	z.Sub(z, &w.term)
}

// Every deduction is nonnegative. Batch small deductions without
// overflowing, even when the total of the deductions needs more bits.
func (w *wide) deduct(z *big.Int, value int64) {
	if value > (1<<63-1)-w.pending {
		w.flush(z)
	}
	w.pending += value
}

func (w *wide) flush(z *big.Int) {
	if w.pending != 0 {
		z.Sub(z, w.adjustment.SetInt64(w.pending))
		w.pending = 0
	}
}

func crossSum(a, b moments, left, right []moments) *big.Int {
	if fitsCross(a, b) {
		result := cross(a, b)
		for i := range left {
			if left[i].count != 0 && right[i].count != 0 {
				result -= cross(left[i], right[i])
			}
		}
		return big.NewInt(result)
	}
	var w wide
	result := new(big.Int)
	w.cross(result, a, b)
	for i := range left {
		x, y := left[i], right[i]
		if x.count == 0 || y.count == 0 {
			continue
		}
		if fitsCross(x, y) {
			w.deduct(result, cross(x, y))
		} else {
			w.cross(&w.adjustment, x, y)
			result.Sub(result, &w.adjustment)
		}
	}
	w.flush(result)
	return result
}

func selfSum(a moments, groups []moments) *big.Int {
	if fitsDet(a) {
		result := det(a)
		for i := range groups {
			if groups[i].count > 1 {
				result -= det(groups[i])
			}
		}
		return big.NewInt(2 * result)
	}
	var w wide
	result := new(big.Int)
	w.det(result, a)
	for i := range groups {
		g := groups[i]
		if g.count <= 1 {
			continue
		}
		if fitsDet(g) {
			w.deduct(result, det(g))
		} else {
			w.det(&w.adjustment, g)
			result.Sub(result, &w.adjustment)
		}
	}
	w.flush(result)
	return result.Lsh(result, 1)
}
