package main

import "math/bits"

// Each pair includes a comma so the two-digit part of a dense row can
// be appended with one copy. Longer numbers also use the same digits.
const pairsBQ = "00,01,02,03,04,05,06,07,08,09," +
	"10,11,12,13,14,15,16,17,18,19," +
	"20,21,22,23,24,25,26,27,28,29," +
	"30,31,32,33,34,35,36,37,38,39," +
	"40,41,42,43,44,45,46,47,48,49," +
	"50,51,52,53,54,55,56,57,58,59," +
	"60,61,62,63,64,65,66,67,68,69," +
	"70,71,72,73,74,75,76,77,78,79," +
	"80,81,82,83,84,85,86,87,88,89," +
	"90,91,92,93,94,95,96,97,98,99,"

// Count present term numbers up to and including limit.
func prefixBQ(row []uint64, limit, total int) int {
	if limit >= 64*len(row) {
		return total
	}
	count := 0
	for _, w := range row[:limit/64] {
		count += bits.OnesCount64(w)
	}
	mask := uint64(1)<<(limit%64) - 1
	return count + bits.OnesCount64(row[limit/64]&mask)
}

func appendBQ(dst []byte, row []uint64) []byte {
	hits := 0
	for _, w := range row {
		hits += bits.OnesCount64(w)
	}
	if hits == 0 {
		return append(dst, '[', ']')
	}

	// Allow four digits and a comma per hit, then deduct one digit at
	// each decimal boundary only if the destination could be too small.
	space := cap(dst) - len(dst)
	need := 1 + 5*hits
	if space < need {
		need -= prefixBQ(row, 9, hits) + prefixBQ(row, 99, hits) + prefixBQ(row, 999, hits)
		if space < need {
			// Leave room for further rows when accumulating a large document.
			grown := make([]byte, len(dst), len(dst)+max(need, len(dst)/2))
			copy(grown, dst)
			dst = grown
		}
	}

	dst = append(dst, '[')
	if hits >= 60*len(row) {
		// At most four holes per word on average. A run can cross word boundaries.
		first := 1
		for i, w := range row {
			for holes := ^w; holes != 0; holes &= holes - 1 {
				gap := 64*i + bits.TrailingZeros64(holes) + 1
				if first < gap {
					dst = spanBQ(dst, first, gap)
				}
				first = gap + 1
			}
		}
		dst = spanBQ(dst, first, 64*len(row)+1)
	} else {
		for i, w := range row {
			for ; w != 0; w &= w - 1 {
				n := 64*i + bits.TrailingZeros64(w) + 1
				switch {
				case n < 10:
					dst = append(dst, '0'+byte(n), ',')
				case n < 100:
					dst = append(dst, pairsBQ[3*n:3*n+3]...)
				default:
					h, t := n/100, 3*(n%100)
					if h < 10 {
						dst = append(dst, '0'+byte(h), pairsBQ[t], pairsBQ[t+1], ',')
					} else {
						dst = append(dst, pairsBQ[3*h], pairsBQ[3*h+1], pairsBQ[t], pairsBQ[t+1], ',')
					}
				}
			}
		}
	}
	dst[len(dst)-1] = ']'
	return dst
}

// Emit [first, stop) with a trailing comma. Each block of a hundred shares
// its leading digits. Group four numbers per append to share a capacity check.
func spanBQ(dst []byte, first, stop int) []byte {
	if first < 10 {
		const unitsBQ = "0,1,2,3,4,5,6,7,8,9,"
		end := min(10, stop)
		dst = append(dst, unitsBQ[2*first:2*end]...)
		first = end
	}
	for first < stop {
		head := first / 100
		base := head * 100
		end := min(stop, base+100)
		tail := pairsBQ[3*(first-base) : 3*(end-base)]
		switch {
		case head == 0:
			dst = append(dst, tail...)
		case head < 10:
			a := '0' + byte(head)
			for len(tail) >= 12 {
				dst = append(dst, a, tail[0], tail[1], ',', a, tail[3], tail[4], ',',
					a, tail[6], tail[7], ',', a, tail[9], tail[10], ',')
				tail = tail[12:]
			}
			for len(tail) >= 3 {
				dst = append(dst, a, tail[0], tail[1], ',')
				tail = tail[3:]
			}
		default:
			a, b := pairsBQ[3*head], pairsBQ[3*head+1]
			for len(tail) >= 12 {
				dst = append(dst, a, b, tail[0], tail[1], ',', a, b, tail[3], tail[4], ',',
					a, b, tail[6], tail[7], ',', a, b, tail[9], tail[10], ',')
				tail = tail[12:]
			}
			for len(tail) >= 3 {
				dst = append(dst, a, b, tail[0], tail[1], ',')
				tail = tail[3:]
			}
		}
		first = end
	}
	return dst
}
