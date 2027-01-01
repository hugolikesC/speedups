package main

import "math/bits"

// Each remainder modulo 100 gets two decimal digits, including leading zeros.
const pairsD = "00010203040506070809" +
	"10111213141516171819" +
	"20212223242526272829" +
	"30313233343536373839" +
	"40414243444546474849" +
	"50515253545556575859" +
	"60616263646566676869" +
	"70717273747576777879" +
	"80818283848586878889" +
	"90919293949596979899"

// Each number uses its decimal digits plus one delimiter. Only the
// words containing 9, 99 and 999 straddle changes in decimal width.
func payloadD(row []uint64) int {
	size := 0
	for i, word := range row {
		if word == 0 {
			continue
		}
		n := bits.OnesCount64(word)
		switch {
		case i == 0:
			size += 3*n - bits.OnesCount64(word&(1<<9-1))
		case i == 99/64:
			size += 4*n - bits.OnesCount64(word&(1<<(99%64)-1))
		case i < 999/64:
			size += 4 * n
		case i == 999/64:
			size += 5*n - bits.OnesCount64(word&(1<<(999%64)-1))
		default:
			size += 5 * n
		}
	}
	return size
}

// appendD emits one-based term numbers in order. A fresh buffer can
// grow once, and a sufficiently large buffer needs no counting pass.
func appendD(dst []byte, row []uint64) []byte {
	start := len(dst)
	if room := cap(dst) - start; room < 1+5*64*len(row) {
		payload := payloadD(row)
		if payload == 0 {
			return append(dst, '[', ']')
		}
		if room < 1+payload {
			// Grow once using the usual append policy, then fill that space.
			dst = append(dst, make([]byte, 1+payload)...)[:start]
		}
	}

	dst = append(dst, '[')
	for i, word := range row {
		for word != 0 {
			n := uint32(i*64 + bits.TrailingZeros64(word) + 1)
			word &= word - 1
			switch {
			case n < 10:
				dst = append(dst, '0'+byte(n), ',')
			case n < 100:
				dst = append(dst, pairsD[2*n], pairsD[2*n+1], ',')
			case n < 1000:
				lo := 2 * (n % 100)
				dst = append(dst, '0'+byte(n/100), pairsD[lo], pairsD[lo+1], ',')
			default:
				hi, lo := 2*(n/100), 2*(n%100)
				dst = append(dst, pairsD[hi], pairsD[hi+1], pairsD[lo], pairsD[lo+1], ',')
			}
		}
	}
	// The final number's delimiter is the closing bracket.
	if len(dst) == start+1 {
		return append(dst, ']')
	}
	dst[len(dst)-1] = ']'
	return dst
}
