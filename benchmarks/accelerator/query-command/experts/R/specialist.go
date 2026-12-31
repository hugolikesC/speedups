package expert

import "math/big"

type moments struct {
	n, h, l, hl int64
}

func (m *moments) add(h, l, hl int64) {
	m.n++
	m.h += h
	m.l += l
	m.hl += hl
}

// Sum (H-h)*(L-l) over the indexed rows outside this folder.
func (m *moments) outside(f *moments, h, l, hl int64) int64 {
	return (m.hl - f.hl) + (m.n-f.n)*hl - (m.h-f.h)*l - (m.l-f.l)*h
}

// Slot zero represents a folder missing from the index.
type folders struct {
	low   int64
	ids   map[int64]int
	slots []moments
}

// Only keys from the smaller table need writable slots.
func (f *folders) touch(key int64) *moments {
	if f.ids == nil {
		return &f.slots[1+key-f.low]
	}
	id := f.ids[key]
	if id == 0 {
		id = len(f.ids) + 1
		f.ids[key] = id
	}
	return &f.slots[id]
}

func (f *folders) lookup(key int64) *moments {
	if f.ids != nil {
		return &f.slots[f.ids[key]]
	}
	i := uint64(key - f.low)
	if i >= uint64(len(f.slots)-1) {
		return &f.slots[0]
	}
	return &f.slots[i+1]
}

// Solve counts both table bindings independently, including duplicate rows.
func Solve(left, right []Row) *big.Int {
	answer := new(big.Int)
	if len(left) == 0 || len(right) == 0 {
		return answer
	}
	// Swapping the tables negates both differences and preserves the filter.
	if len(left) > len(right) {
		left, right = right, left
	}
	if len(left) == 1 {
		x := &left[0]
		var total int64
		for i := range right {
			y := &right[i]
			if x[1] != y[1] {
				total += (x[2] - y[2]) * (x[3] - y[3])
			}
		}
		return answer.SetInt64(total)
	}

	low, high := left[0][1], left[0][1]
	same := len(left) == len(right)
	for i := range left {
		x := &left[i]
		if x[1] < low {
			low = x[1]
		}
		if x[1] > high {
			high = x[1]
		}
		if same {
			y := &right[i]
			same = x[1] == y[1] && x[2] == y[2] && x[3] == y[3]
		}
	}
	if same && low == high {
		return answer
	}

	f := folders{low: low}
	width := int(high - low + 1)
	if width <= 2*len(left) {
		f.slots = make([]moments, width+1)
	} else {
		f.ids = make(map[int64]int, len(left))
		f.slots = make([]moments, len(left)+1)
	}

	var all moments
	if !same {
		for i := range left {
			r := &left[i]
			h, l := r[2], r[3]
			hl := h * l
			all.add(h, l, hl)
			f.touch(r[1]).add(h, l, hl)
		}
	}

	// At most 4*10^12 in absolute value per pair. Even a partial sum
	// inside one block fits. With at most 16384 rows, block is at least 140.
	const maxPairs = (1<<63 - 1) / (4 * 1000000 * 1000000)
	block := maxPairs / len(left)
	var part big.Int
	for start := 0; start < len(right); start += block {
		end := start + block
		if end > len(right) {
			end = len(right)
		}
		var total int64
		if same {
			// Compare each row with its predecessors before inserting it.
			for i := start; i < end; i++ {
				r := &right[i]
				h, l := r[2], r[3]
				hl := h * l
				group := f.touch(r[1])
				total += all.outside(group, h, l, hl)
				all.add(h, l, hl)
				group.add(h, l, hl)
			}
		} else {
			for i := start; i < end; i++ {
				r := &right[i]
				h, l := r[2], r[3]
				total += all.outside(f.lookup(r[1]), h, l, h*l)
			}
		}
		if start == 0 {
			answer.SetInt64(total)
		} else {
			answer.Add(answer, part.SetInt64(total))
		}
	}
	if same {
		// The diagonal is excluded. Reversing each remaining pair doubles the sum.
		answer.Lsh(answer, 1)
	}
	return answer
}
