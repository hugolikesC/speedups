package main

import "math/bits"

// A leading pair is used as-is for two or four digits. A trailing pair
// keeps its leading zero even when the hundreds digit is nonzero.
const pairsCO = "00010203040506070809" +
	"10111213141516171819" +
	"20212223242526272829" +
	"30313233343536373839" +
	"40414243444546474849" +
	"50515253545556575859" +
	"60616263646566676869" +
	"70717273747576777879" +
	"80818283848586878889" +
	"90919293949596979899"

// A nonempty row costs one opening bracket and one delimiter per
// number. Only the words straddling 10, 100 and 1000 have mixed widths.
func reserveCO(dst []byte, row []uint64, first int) []byte {
	size := 1
	for i := first; i < len(row); i++ {
		word := row[i]
		if word == 0 {
			continue
		}
		n := bits.OnesCount64(word)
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
	if size > cap(dst)-len(dst) {
		// Use normal append growth so a caller accumulating many rows
		// can reuse spare capacity on the next call.
		dst = append(dst, make([]byte, size)...)[:len(dst)]
	}
	return dst
}

func appendCO(dst []byte, row []uint64) []byte {
	first := 0
	for first < len(row) && row[first] == 0 {
		first++
	}
	if first == len(row) {
		return append(dst, '[', ']')
	}
	for row[len(row)-1] == 0 {
		row = row[:len(row)-1]
	}
	// Skip the sizing pass when even five bytes per bit would fit.
	if cap(dst)-len(dst) < 1+320*(len(row)-first) {
		dst = reserveCO(dst, row, first)
	}

	dst = append(dst, '[')
	for i := first; i < len(row); i++ {
		for mask := row[i]; mask != 0; mask &= mask - 1 {
			// IDs are in 1..4096. One unsigned division splits both pairs.
			n := uint32(64*i + bits.TrailingZeros64(mask) + 1)
			if n < 100 {
				if n < 10 {
					dst = append(dst, '0'+byte(n), ',')
				} else {
					dst = append(dst, pairsCO[2*n], pairsCO[2*n+1], ',')
				}
				continue
			}
			hi := n / 100
			lo := 2 * (n - 100*hi)
			if hi < 10 {
				dst = append(dst, '0'+byte(hi), pairsCO[lo], pairsCO[lo+1], ',')
			} else {
				dst = append(dst, pairsCO[2*hi], pairsCO[2*hi+1], pairsCO[lo], pairsCO[lo+1], ',')
			}
		}
	}
	dst[len(dst)-1] = ']'
	return dst
}
