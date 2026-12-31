package expert

import "math/big"

// Solve sums page lines times outgoing links for every matching document ID.
// The first table contains pages. The second contains link counts.
func Solve(left, right []Row) *big.Int {
	if len(left) == 0 || len(right) == 0 {
		return new(big.Int)
	}
	// Equal, strictly increasing ID sequences certify a one-to-one join.
	// Discard any tentative subtotal on the first mismatch or repetition.
	if len(left) == len(right) {
		var sum int64
		last := int64(-1000001)
		for i := range left {
			key := left[i][0]
			if key <= last || key != right[i][0] {
				return grouped(left, right)
			}
			sum += left[i][3] * right[i][2]
			last = key
		}
		return big.NewInt(sum)
	}
	return grouped(left, right)
}

func grouped(pages, counts []Row) *big.Int {
	build, probe := counts, pages
	stored, weight := 2, 3
	if len(pages) < len(counts) {
		build, probe = pages, counts
		stored, weight = 3, 2
	}
	// One ID needs a single scan. Allow repeated scans only for tiny inputs.
	if len(build) == 1 || (len(build) <= 4 && len(probe) <= 16) {
		var sum int64
		for i := range build {
			key := build[i][0]
			var matches int64
			for j := range probe {
				if probe[j][0] == key {
					matches += probe[j][weight]
				}
			}
			sum += matches * build[i][stored]
		}
		return big.NewInt(sum)
	}

	// Stop measuring the span once a dense index would be too large.
	limit := int64(2 * len(build))
	lo, hi := build[0][0], build[0][0]
	for i := 1; i < len(build); i++ {
		key := build[i][0]
		if key < lo {
			lo = key
		} else if key > hi {
			hi = key
		}
		if hi-lo >= limit {
			break
		}
	}
	var dense []int64
	var sparse map[int64]int64
	if hi-lo < limit {
		dense = make([]int64, hi-lo+1)
		for i := range build {
			dense[build[i][0]-lo] += build[i][stored]
		}
	} else {
		sparse = make(map[int64]int64, len(build))
		for i := range build {
			sparse[build[i][0]] += build[i][stored]
		}
	}

	// A probe row stands for at most len(build) raw products. Bound
	// each block by the absolute sum, regardless of cancellation.
	const pairsPerBlock = (1<<63 - 1) / (1000000 * 1000000)
	block := pairsPerBlock / len(build)
	answer := new(big.Int)
	var part big.Int
	for start := 0; start < len(probe); start += block {
		end := start + block
		if end > len(probe) {
			end = len(probe)
		}
		var sum int64
		if dense != nil {
			for i := start; i < end; i++ {
				offset := uint64(probe[i][0] - lo)
				if offset < uint64(len(dense)) {
					sum += probe[i][weight] * dense[offset]
				}
			}
		} else {
			for i := start; i < end; i++ {
				sum += probe[i][weight] * sparse[probe[i][0]]
			}
		}
		if start == 0 {
			answer.SetInt64(sum)
		} else {
			answer.Add(answer, part.SetInt64(sum))
		}
	}
	return answer
}
