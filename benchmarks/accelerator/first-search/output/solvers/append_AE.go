package main

import "math/bits"

// Two decimal digits per entry, including a leading zero for the low
// half of a number such as 1007.
const pairsAE = "00010203040506070809" +
	"10111213141516171819" +
	"20212223242526272829" +
	"30313233343536373839" +
	"40414243444546474849" +
	"50515253545556575859" +
	"60616263646566676869" +
	"70717273747576777879" +
	"80818283848586878889" +
	"90919293949596979899"

// For a nonempty result, count one opening bracket and one separator
// per number. The separator after the last number becomes the closing
// bracket. The first 9 entries of word 0, 35 of word 1 and 39 of word 15
// are one digit shorter than the rest of their word (through 9, 99 and 999).
func sizeAE(row []uint64, first int) int {
	size := 1
	for i, word := range row {
		if word == 0 {
			continue
		}
		count := bits.OnesCount64(word)
		index := first + i
		switch {
		case index == 0:
			size += 3*count - bits.OnesCount64(word&((1<<9)-1))
		case index == 1:
			size += 4*count - bits.OnesCount64(word&((1<<35)-1))
		case index < 15:
			size += 4 * count
		case index == 15:
			size += 5*count - bits.OnesCount64(word&((1<<39)-1))
		default:
			size += 5 * count
		}
	}
	return size
}

func appendAE(dst []byte, row []uint64) []byte {
	first := 0
	for first < len(row) && row[first] == 0 {
		first++
	}
	if first == len(row) {
		return append(dst, '[', ']')
	}
	row = row[first:]
	for row[len(row)-1] == 0 {
		row = row[:len(row)-1]
	}

	// A reusable destination with room for the densest possible row
	// needs no counting pass. Otherwise grow at most once.
	free := cap(dst) - len(dst)
	if free < 1+5*64*len(row) {
		if need := sizeAE(row, first); need > free {
			prefix := len(dst)
			dst = append(dst, make([]byte, need)...)[:prefix]
		}
	}

	dst = append(dst, '[')
	for i, word := range row {
		base := (first+i)*64 + 1
		for word != 0 {
			n := base + bits.TrailingZeros64(word)
			word &= word - 1
			// Append the separator with the digits in a single operation.
			switch {
			case n < 10:
				dst = append(dst, '0'+byte(n), ',')
			case n < 100:
				dst = append(dst, pairsAE[2*n], pairsAE[2*n+1], ',')
			default:
				hi, lo := n/100, 2*(n%100)
				if hi < 10 {
					dst = append(dst, '0'+byte(hi), pairsAE[lo], pairsAE[lo+1], ',')
				} else {
					dst = append(dst, pairsAE[2*hi], pairsAE[2*hi+1],
						pairsAE[lo], pairsAE[lo+1], ',')
				}
			}
		}
	}
	dst[len(dst)-1] = ']'
	return dst
}
