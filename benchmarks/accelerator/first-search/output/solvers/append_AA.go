package main

import "math/bits"

const digitsAA = "00010203040506070809" +
	"10111213141516171819" +
	"20212223242526272829" +
	"30313233343536373839" +
	"40414243444546474849" +
	"50515253545556575859" +
	"60616263646566676869" +
	"70717273747576777879" +
	"80818283848586878889" +
	"90919293949596979899"

// appendAA reserves the exact output size and fills the array backwards.
// Each number gets a leading comma. The first comma becomes the opening
// bracket, so only the closing bracket needs a separate byte.
func appendAA(dst []byte, row []uint64) []byte {
	size := 1
	var live uint64
	for i, word := range row {
		if word == 0 {
			continue
		}
		live |= uint64(1) << uint(i)
		n := bits.OnesCount64(word)
		// Charge the widest number in the word, then correct the bits
		// below 10, 100 or 1000 in the three words crossing a boundary.
		switch {
		case i == 0:
			size += 3*n - bits.OnesCount64(word&((1<<9)-1))
		case i == 1:
			size += 4*n - bits.OnesCount64(word&((1<<(99-64))-1))
		case i < 15:
			size += 4 * n
		case i == 15:
			size += 5*n - bits.OnesCount64(word&((1<<(999-15*64))-1))
		default:
			size += 5 * n
		}
	}
	if live == 0 {
		return append(dst, '[', ']')
	}

	start := len(dst)
	if size <= cap(dst)-start {
		dst = dst[:start+size]
	} else {
		dst = append(dst, make([]byte, size)...)
	}
	pos := len(dst) - 1
	dst[pos] = ']'

	// The second bitmap skips empty words. Within a word the bit length
	// is already the one-based position of the largest remaining match.
	for live != 0 {
		i := bits.Len64(live) - 1
		live ^= uint64(1) << uint(i)
		for word := row[i]; word != 0; {
			top := bits.Len64(word)
			word ^= uint64(1) << uint(top-1)
			value := uint32(i*64 + top)

			// If needed, emit the low pair with both digits, even for 00.
			if value >= 100 {
				lo := 2 * (value % 100)
				pos -= 2
				dst[pos], dst[pos+1] = digitsAA[lo], digitsAA[lo+1]
				value /= 100
			}
			if value < 10 {
				pos -= 2
				dst[pos], dst[pos+1] = ',', '0'+byte(value)
			} else {
				hi := 2 * value
				pos -= 3
				dst[pos], dst[pos+1], dst[pos+2] = ',', digitsAA[hi], digitsAA[hi+1]
			}
		}
	}
	dst[start] = '['
	return dst
}
