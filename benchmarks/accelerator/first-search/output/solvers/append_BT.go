package main

import "math/bits"

const singleMaskBT = 1<<9 - 1

const pairsBT = "00010203040506070809" +
	"10111213141516171819" +
	"20212223242526272829" +
	"30313233343536373839" +
	"40414243444546474849" +
	"50515253545556575859" +
	"60616263646566676869" +
	"70717273747576777879" +
	"80818283848586878889" +
	"90919293949596979899"

// For a nonempty result, count one opening bracket and a separator per
// number. Only words 0, 1 and 15 contain numbers of two different widths.
func sizeBT(row []uint64) int {
	n := 1
	for i, word := range row {
		if word == 0 {
			continue
		}
		count := bits.OnesCount64(word)
		switch {
		case i == 0:
			n += 3*count - bits.OnesCount64(word&singleMaskBT)
		case i == 1:
			n += 4*count - bits.OnesCount64(word&(1<<(100-65)-1))
		case i < 15:
			n += 4 * count
		case i == 15:
			n += 5*count - bits.OnesCount64(word&(1<<(1000-961)-1))
		default:
			n += 5 * count
		}
	}
	return n
}

func appendBT(dst []byte, row []uint64) []byte {
	for len(row) > 0 && row[len(row)-1] == 0 {
		row = row[:len(row)-1]
	}
	if len(row) == 0 {
		return append(dst, '[', ']')
	}

	// With enough space even for a full row, skip the sizing pass.
	if free := cap(dst) - len(dst); free < 1+320*len(row) {
		if need := sizeBT(row); free < need {
			dst = append(dst, make([]byte, need)...)[:len(dst)]
		}
	}
	dst = append(dst, '[')
	for i, word := range row {
		if word == 0 {
			continue
		}
		if i == 0 {
			for small := word & singleMaskBT; small != 0; small &= small - 1 {
				dst = append(dst, '1'+byte(bits.TrailingZeros64(small)), ',')
			}
			word &^= singleMaskBT
		}

		// At most one multiple of 100 splits the word. Split there so
		// every number in the inner loop shares its decimal prefix.
		base := 64*i + 1
		for high, low := base/100, base%100; word != 0; high, low = high+1, 0 {
			width := 100 - low
			// A shift by 64 or more leaves the entire word in this group.
			group := word & (uint64(1)<<width - 1)
			word >>= width
			switch {
			case high == 0:
				for ; group != 0; group &= group - 1 {
					j := 2 * (low + bits.TrailingZeros64(group))
					dst = append(dst, pairsBT[j], pairsBT[j+1], ',')
				}
			case high < 10:
				prefix := '0' + byte(high)
				for ; group != 0; group &= group - 1 {
					j := 2 * (low + bits.TrailingZeros64(group))
					dst = append(dst, prefix, pairsBT[j], pairsBT[j+1], ',')
				}
			default:
				a, b := pairsBT[2*high], pairsBT[2*high+1]
				for ; group != 0; group &= group - 1 {
					j := 2 * (low + bits.TrailingZeros64(group))
					dst = append(dst, a, b, pairsBT[j], pairsBT[j+1], ',')
				}
			}
		}
	}
	dst[len(dst)-1] = ']'
	return dst
}
