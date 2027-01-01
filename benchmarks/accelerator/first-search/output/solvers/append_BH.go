package main

import "math/bits"

const pairsBH = "00010203040506070809" +
	"10111213141516171819" +
	"20212223242526272829" +
	"30313233343536373839" +
	"40414243444546474849" +
	"50515253545556575859" +
	"60616263646566676869" +
	"70717273747576777879" +
	"80818283848586878889" +
	"90919293949596979899"

// Count digits plus one separator per match. Words 0, 1 and 15
// straddle a decimal boundary at term 10, 100 and 1000 respectively.
func payloadBH(row []uint64) int {
	size := 3*bits.OnesCount64(row[0]) - bits.OnesCount64(row[0]&((1<<9)-1))
	if len(row) == 1 {
		return size
	}
	size -= bits.OnesCount64(row[1] & ((1 << 35) - 1))
	for _, w := range row[1:min(16, len(row))] {
		size += 4 * bits.OnesCount64(w)
	}
	if len(row) >= 16 {
		size += bits.OnesCount64(row[15] >> 39)
		for _, w := range row[16:] {
			size += 5 * bits.OnesCount64(w)
		}
	}
	return size
}

func appendBH(dst []byte, row []uint64) []byte {
	start := len(dst)
	spare := cap(dst) - start
	// A full row takes three bytes per term except for the first nine,
	// with extra digits from 100 and 1000. Skip counting if it fits.
	terms := len(row) * 64
	if spare == 0 || spare < 1+3*terms-9+max(0, terms-99)+max(0, terms-999) {
		n := payloadBH(row)
		if n == 0 {
			return append(dst, '[', ']')
		}
		if spare < n+1 {
			// Reserve once. Grow long prefixes geometrically so a sequence
			// of small rows does not require a copy on every call.
			grown := make([]byte, start, start+max(n+1, start/4))
			copy(grown, dst)
			dst = grown
		}
	}
	dst = append(dst, '[')
	for i, w := range row {
		base := uint32(64*i + 1)
		for ; w != 0; w &= w - 1 {
			n := base + uint32(bits.TrailingZeros64(w))
			switch {
			case n >= 1000:
				high, low := 2*(n/100), 2*(n%100)
				dst = append(dst, pairsBH[high], pairsBH[high+1], pairsBH[low], pairsBH[low+1], ',')
			case n >= 100:
				low := 2 * (n % 100)
				dst = append(dst, '0'+byte(n/100), pairsBH[low], pairsBH[low+1], ',')
			case n >= 10:
				dst = append(dst, pairsBH[2*n], pairsBH[2*n+1], ',')
			default:
				dst = append(dst, '0'+byte(n), ',')
			}
		}
	}
	// The final comma occupies the closing bracket's slot.
	if len(dst) == start+1 {
		return append(dst, ']')
	}
	dst[len(dst)-1] = ']'
	return dst
}
