package expert

import "math/big"

type moments struct {
	count, sum, squares int64
}

func (m *moments) include(x int64) {
	m.count++
	m.sum += x
	m.squares += x * x
}

// Sum (x-y)^2 over every y in this directory. A missing key gives zero.
func (m moments) distance(x int64) int64 {
	return m.squares + x*(m.count*x-2*m.sum)
}

// Solve compares traffic (left) with traffic2 (right). Every physical
// row on either side participates, including copies of the same row.
func Solve(left, right []Row) *big.Int {
	var total big.Int
	if len(left) == 0 || len(right) == 0 {
		return &total
	}

	// Squaring removes the sign change when indexing the other side.
	build, probe := left, right
	if len(right) < len(left) {
		build, probe = right, left
	}
	low, high := build[0][0], build[0][0]
	runs := 1
	for i := 1; i < len(build); i++ {
		key := build[i][0]
		if key == build[i-1][0] {
			continue
		}
		runs++
		if key < low {
			low = key
		} else if key > high {
			high = key
		}
	}

	var dense []moments
	var sparse map[int64]moments
	if span := high - low + 1; span <= int64(len(build)) {
		dense = make([]moments, span)
		for i := range build {
			dense[build[i][0]-low].include(build[i][3])
		}
	} else {
		// Run count bounds the number of distinct keys even without sorting.
		// A directory that reappears extends its previous moments.
		sparse = make(map[int64]moments, runs)
		for i := 0; i < len(build); {
			key := build[i][0]
			m := sparse[key]
			for ; i < len(build) && build[i][0] == key; i++ {
				m.include(build[i][3])
			}
			sparse[key] = m
		}
	}

	// Charge each probe for a match with every indexed row at the
	// largest possible squared difference. At least 140 probes fit.
	const safePairs = (1<<63 - 1) / (2_000_000 * 2_000_000)
	blockSize := safePairs / len(build)
	var tmp big.Int
	for len(probe) > 0 {
		n := blockSize
		if len(probe) < n {
			n = len(probe)
		}
		rows := probe[:n]
		probe = probe[n:]
		var subtotal int64
		if dense != nil {
			for i := range rows {
				offset := rows[i][0] - low
				if uint64(offset) < uint64(len(dense)) {
					subtotal += dense[offset].distance(rows[i][3])
				}
			}
		} else {
			for i := 0; i < len(rows); {
				key := rows[i][0]
				m := sparse[key]
				for ; i < len(rows) && rows[i][0] == key; i++ {
					subtotal += m.distance(rows[i][3])
				}
			}
		}
		if subtotal != 0 {
			if total.Sign() == 0 {
				total.SetInt64(subtotal)
			} else {
				total.Add(&total, tmp.SetInt64(subtotal))
			}
		}
	}
	return &total
}
