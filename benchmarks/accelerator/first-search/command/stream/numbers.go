package main

import "math/bits"

// Adjacent bytes give the two decimal digits of a value from 0 to 99.
const pairsAY = "00010203040506070809" +
	"10111213141516171819" +
	"20212223242526272829" +
	"30313233343536373839" +
	"40414243444546474849" +
	"50515253545556575859" +
	"60616263646566676869" +
	"70717273747576777879" +
	"80818283848586878889" +
	"90919293949596979899"

func appendAY(dst []byte, row []uint64) []byte {
	start := len(dst)
	for i, word := range row {
		if word == 0 {
			continue
		}
		if i == 0 {
			// Only the first nine bits need a single digit.
			for word&((1<<9)-1) != 0 {
				dst = append(dst, ',', '1'+byte(bits.TrailingZeros64(word)))
				word &= word - 1
			}
			// The rest of this word ends at 64. No split is needed.
			for word != 0 {
				p := 2 * (1 + bits.TrailingZeros64(word))
				dst = append(dst, ',', pairsAY[p], pairsAY[p+1])
				word &= word - 1
			}
			continue
		}

		// A word spans at most two hundreds. Split it so the decimal
		// prefix and digit count are constant throughout each inner loop.
		base := 64*i + 1
		for word != 0 {
			hundreds := (base + bits.TrailingZeros64(word)) / 100
			offset := base - 100*hundreds
			// The shift yields zero if the next hundred is beyond the
			// word. Unsigned subtraction then selects all remaining bits.
			group := word & ((uint64(1) << uint(100-offset)) - 1)
			word ^= group
			switch {
			case hundreds == 0:
				for group != 0 {
					p := 2 * (offset + bits.TrailingZeros64(group))
					dst = append(dst, ',', pairsAY[p], pairsAY[p+1])
					group &= group - 1
				}
			case hundreds < 10:
				digit := byte('0' + hundreds)
				for group != 0 {
					p := 2 * (offset + bits.TrailingZeros64(group))
					dst = append(dst, ',', digit, pairsAY[p], pairsAY[p+1])
					group &= group - 1
				}
			default:
				a, b := pairsAY[2*hundreds], pairsAY[2*hundreds+1]
				for group != 0 {
					p := 2 * (offset + bits.TrailingZeros64(group))
					dst = append(dst, ',', a, b, pairsAY[p], pairsAY[p+1])
					group &= group - 1
				}
			}
		}
	}
	// Replace the first separator once, leaving any earlier bytes intact.
	if len(dst) == start {
		return append(dst, '[', ']')
	}
	dst[start] = '['
	return append(dst, ']')
}
