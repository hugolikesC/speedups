package main

import "math/bits"

// Both the suffix within a hundred and the prefix above 999 use this table.
const pairsAN = "00010203040506070809" +
	"10111213141516171819" +
	"20212223242526272829" +
	"30313233343536373839" +
	"40414243444546474849" +
	"50515253545556575859" +
	"60616263646566676869" +
	"70717273747576777879" +
	"80818283848586878889" +
	"90919293949596979899"

const oneDigitAN uint64 = 1<<9 - 1

// Count one separator per number. The first separator becomes '['.
// Words 0, 1 and 15 straddle the changes at 10, 100 and 1000.
func bodyAN(row []uint64) int {
	n := 3*bits.OnesCount64(row[0]) - bits.OnesCount64(row[0]&oneDigitAN)
	if len(row) > 1 {
		n -= bits.OnesCount64(row[1] & ((1 << 35) - 1))
		for _, w := range row[1:min(len(row), 16)] {
			n += 4 * bits.OnesCount64(w)
		}
	}
	if len(row) >= 16 {
		n += bits.OnesCount64(row[15] >> 39)
		for _, w := range row[16:] {
			n += 5 * bits.OnesCount64(w)
		}
	}
	return n
}

func appendAN(dst []byte, row []uint64) []byte {
	start := len(dst)
	// Skip sizing when even a full row of four-digit terms fits.
	if room := cap(dst) - start; len(row) > 0 && room < 64*5*len(row)+1 {
		n := bodyAN(row)
		if n == 0 {
			return append(dst, '[', ']')
		}
		if room < n+1 {
			// Grow once, reserving the body and closing bracket.
			dst = append(dst, make([]byte, n+1)...)[:start]
		}
	}

	for i, word := range row {
		if word == 0 {
			continue
		}
		base := 64*i + 1
		if i == 0 {
			for small := word & oneDigitAN; small != 0; small &= small - 1 {
				dst = append(dst, ',', '1'+byte(bits.TrailingZeros64(small)))
			}
			word >>= 9
			base = 10
		}

		// A word spans at most two hundreds. Peel runs of four from
		// each group, then visit just the remaining set bits. Each run
		// takes its eight suffix digits from a single table slice.
		hi := base / 100
		lo := base - 100*hi
		for word != 0 {
			// A shift of 64 or more gives an empty remainder.
			width := uint(100 - lo)
			group := word & ((uint64(1) << width) - 1)
			word >>= width
			switch {
			case hi == 0:
				for group&15 == 15 {
					s := pairsAN[2*lo : 2*lo+8]
					dst = append(dst, ',', s[0], s[1], ',', s[2], s[3],
						',', s[4], s[5], ',', s[6], s[7])
					lo += 4
					group >>= 4
				}
				for ; group != 0; group &= group - 1 {
					k := 2 * (lo + bits.TrailingZeros64(group))
					dst = append(dst, ',', pairsAN[k], pairsAN[k+1])
				}
			case hi < 10:
				d := '0' + byte(hi)
				for group&15 == 15 {
					s := pairsAN[2*lo : 2*lo+8]
					dst = append(dst, ',', d, s[0], s[1], ',', d, s[2], s[3],
						',', d, s[4], s[5], ',', d, s[6], s[7])
					lo += 4
					group >>= 4
				}
				for ; group != 0; group &= group - 1 {
					k := 2 * (lo + bits.TrailingZeros64(group))
					dst = append(dst, ',', d, pairsAN[k], pairsAN[k+1])
				}
			default:
				a, b := pairsAN[2*hi], pairsAN[2*hi+1]
				for group&15 == 15 {
					s := pairsAN[2*lo : 2*lo+8]
					dst = append(dst, ',', a, b, s[0], s[1], ',', a, b, s[2], s[3],
						',', a, b, s[4], s[5], ',', a, b, s[6], s[7])
					lo += 4
					group >>= 4
				}
				for ; group != 0; group &= group - 1 {
					k := 2 * (lo + bits.TrailingZeros64(group))
					dst = append(dst, ',', a, b, pairsAN[k], pairsAN[k+1])
				}
			}
			hi++
			lo = 0
		}
	}
	if len(dst) == start {
		return append(dst, '[', ']')
	}
	dst[start] = '['
	return append(dst, ']')
}
