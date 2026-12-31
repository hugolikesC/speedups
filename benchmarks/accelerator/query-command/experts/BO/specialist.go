package expert

import "math/big"

// Solve sums the extra outgoing-link checks for each matching folder and
// traffic pair. Either side can supply the grouped factor for a directory.
func Solve(left, right []Row) *big.Int {
	if len(left) == 0 || len(right) == 0 {
		return new(big.Int)
	}
	group, probe := left, right
	gField, pField := 1, 2
	gOffset, pOffset := int64(1), int64(0)
	if len(left) > len(right) {
		group, probe = right, left
		gField, pField = 2, 1
		gOffset, pOffset = 0, 1
	}

	lo, hi := group[0][0], group[0][0]
	for i := 1; i < len(group); i++ {
		key := group[i][0]
		if key < lo {
			lo = key
		} else if key > hi {
			hi = key
		}
	}
	// A single directory needs just two sums. Their product can be wide.
	if lo == hi {
		var a, b int64
		for i := range group {
			a += group[i][gField] - gOffset
		}
		if a == 0 {
			return new(big.Int)
		}
		for i := range probe {
			if probe[i][0] == lo {
				b += probe[i][pField] - pOffset
			}
		}
		return new(big.Int).Mul(big.NewInt(a), big.NewInt(b))
	}

	// Limit direct indexing to a linear amount of storage. Gaps have
	// weight zero, as do missing keys in the sparse representation.
	span := hi - lo + 1
	var dense []int64
	var sparse map[int64]int64
	if span <= 4*int64(len(group)) {
		var local [32]int64
		if span <= int64(len(local)) {
			dense = local[:span]
		} else {
			dense = make([]int64, span)
		}
		for i := range group {
			dense[group[i][0]-lo] += group[i][gField] - gOffset
		}
	} else {
		sparse = make(map[int64]int64, len(group))
		for i := range group {
			sparse[group[i][0]] += group[i][gField] - gOffset
		}
	}

	// Every prefix of a block accounts for at most pairLimit physical
	// pairs. Even the sum of their absolute contributions fits int64.
	const pairLimit = (1<<63 - 1) / (1000001 * 1000000)
	block := pairLimit / len(group)
	var answer, part big.Int
	for len(probe) > 0 {
		n := len(probe)
		if n > block {
			n = block
		}
		rows := probe[:n]
		var sum int64
		if dense != nil {
			for i := range rows {
				k := rows[i][0] - lo
				if k >= 0 && k < span {
					sum += dense[k] * (rows[i][pField] - pOffset)
				}
			}
		} else {
			for i := range rows {
				sum += sparse[rows[i][0]] * (rows[i][pField] - pOffset)
			}
		}
		if sum != 0 {
			if answer.Sign() == 0 {
				answer.SetInt64(sum)
			} else {
				answer.Add(&answer, part.SetInt64(sum))
			}
		}
		probe = probe[n:]
	}
	return &answer
}
