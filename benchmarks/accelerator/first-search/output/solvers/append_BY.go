package main

import "math/bits"

const pairsBY = "00010203040506070809" +
	"10111213141516171819" +
	"20212223242526272829" +
	"30313233343536373839" +
	"40414243444546474849" +
	"50515253545556575859" +
	"60616263646566676869" +
	"70717273747576777879" +
	"80818283848586878889" +
	"90919293949596979899"

// sizeBY counts an opening bracket and one comma per number. The final
// comma becomes the closing bracket. The caller has found a nonempty row.
func sizeBY(row []uint64) int {
	// IDs 1..64 take three bytes each except for the first nine.
	size := 1 + 3*bits.OnesCount64(row[0]) - bits.OnesCount64(row[0]&((1<<9)-1))
	if len(row) == 1 {
		return size
	}
	// Count IDs 65..1024 at four bytes each, correcting the two boundaries.
	for _, word := range row[1:min(len(row), 16)] {
		size += 4 * bits.OnesCount64(word)
	}
	size -= bits.OnesCount64(row[1] & ((1 << 35) - 1)) // 65..99
	if len(row) >= 16 {
		size += bits.OnesCount64(row[15] >> 39) // 1000..1024
		for _, word := range row[16:] {
			size += 5 * bits.OnesCount64(word)
		}
	}
	return size
}

func appendBY(dst []byte, row []uint64) []byte {
	for len(row) > 0 && row[len(row)-1] == 0 {
		row = row[:len(row)-1]
	}
	if len(row) == 0 {
		return append(dst, '[', ']')
	}
	// Skip the sizing pass when the buffer can hold even a full bitmap.
	if free := cap(dst) - len(dst); free < 1+320*len(row) {
		if need := sizeBY(row); free < need {
			// Allocate just the result, allowing growth across repeated appends.
			grown := make([]byte, len(dst), max(len(dst)+need, cap(dst)+cap(dst)/2))
			copy(grown, dst)
			dst = grown
		}
	}
	dst = append(dst, '[')
	for i, word := range row {
		for word != 0 {
			// All hits up to the next hundred share the first hit's prefix.
			// A later bit j has suffix first%100 + (j - bit). Fold the
			// fixed part into an offset, which can be negative after a split.
			bit := bits.TrailingZeros64(word)
			first := 64*i + bit + 1
			prefix := first / 100
			offset := first%100 - bit
			// A shift of 64 or more includes the entire remaining word.
			group := word & ((uint64(1) << uint(100-offset)) - 1)
			word ^= group
			switch {
			case prefix >= 10:
				a, b := pairsBY[2*prefix], pairsBY[2*prefix+1]
				for group != 0 {
					k := 2 * (offset + bits.TrailingZeros64(group))
					dst = append(dst, a, b, pairsBY[k], pairsBY[k+1], ',')
					group &= group - 1
				}
			case prefix != 0:
				a := byte('0' + prefix)
				for group != 0 {
					k := 2 * (offset + bits.TrailingZeros64(group))
					dst = append(dst, a, pairsBY[k], pairsBY[k+1], ',')
					group &= group - 1
				}
			default:
				// Only the first word can contain single-digit IDs.
				if i == 0 {
					small := group & ((1 << 9) - 1)
					group ^= small
					for small != 0 {
						dst = append(dst, byte('1'+bits.TrailingZeros64(small)), ',')
						small &= small - 1
					}
				}
				for group != 0 {
					k := 2 * (offset + bits.TrailingZeros64(group))
					dst = append(dst, pairsBY[k], pairsBY[k+1], ',')
					group &= group - 1
				}
			}
		}
	}
	dst[len(dst)-1] = ']'
	return dst
}
