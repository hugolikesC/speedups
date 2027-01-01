package main

import "math/bits"

const (
	pairsR = "00010203040506070809" + "10111213141516171819" +
		"20212223242526272829" + "30313233343536373839" +
		"40414243444546474849" + "50515253545556575859" +
		"60616263646566676869" + "70717273747576777879" +
		"80818283848586878889" + "90919293949596979899"

	// Only words 0, 1 and 15 cross a decimal width boundary.
	to9R   uint64 = 1<<9 - 1
	to99R  uint64 = 1<<(99-1*64) - 1
	to999R uint64 = 1<<(999-15*64) - 1
)

// For a nonempty row, count the opening bracket and a comma after each
// number. The final comma becomes the closing bracket.
func sizeR(row []uint64) int {
	// Charge 3 bytes in word 0, 4 in words 1 through 15 and 5 thereafter.
	// Correct the counts on the three words that straddle a power of ten.
	n := 1 + 3*bits.OnesCount64(row[0]) - bits.OnesCount64(row[0]&to9R)
	if len(row) > 1 {
		n -= bits.OnesCount64(row[1] & to99R)
		for _, word := range row[1:min(len(row), 16)] {
			n += 4 * bits.OnesCount64(word)
		}
	}
	if len(row) > 15 {
		n += bits.OnesCount64(row[15] &^ to999R)
		for _, word := range row[16:] {
			n += 5 * bits.OnesCount64(word)
		}
	}
	return n
}

func appendR(dst []byte, row []uint64) []byte {
	for len(row) != 0 && row[len(row)-1] == 0 {
		row = row[:len(row)-1]
	}
	if len(row) == 0 {
		return append(dst, '[', ']')
	}

	// Skip counting if even a full row fits. Otherwise grow at most once,
	// retaining append's spare capacity when encoding several rows in turn.
	start := len(dst)
	if spare := cap(dst) - start; spare < 1+5*64*len(row) {
		if n := sizeR(row); n > spare {
			dst = append(dst, make([]byte, n)...)[:start]
		}
	}
	dst = append(dst, '[')
	for i, word := range row {
		if word == 0 {
			continue
		}
		base := uint32(64*i + 1)
		// Take the smaller numbers first. Each loop emits a fixed width.
		if i == 0 {
			for word&to9R != 0 {
				dst = append(dst, '1'+byte(bits.TrailingZeros64(word)), ',')
				word &= word - 1
			}
		}
		if i < 2 {
			two := word
			if i == 1 {
				two &= to99R
			}
			word &^= two
			for ; two != 0; two &= two - 1 {
				k := 2 * (base + uint32(bits.TrailingZeros64(two)))
				dst = append(dst, pairsR[k], pairsR[k+1], ',')
			}
		}
		if i < 16 {
			three := word
			if i == 15 {
				three &= to999R
			}
			word &^= three
			for ; three != 0; three &= three - 1 {
				v := base + uint32(bits.TrailingZeros64(three))
				k := 2 * (v % 100)
				dst = append(dst, '0'+byte(v/100), pairsR[k], pairsR[k+1], ',')
			}
		}
		for ; word != 0; word &= word - 1 {
			v := base + uint32(bits.TrailingZeros64(word))
			hi, lo := 2*(v/100), 2*(v%100)
			dst = append(dst, pairsR[hi], pairsR[hi+1], pairsR[lo], pairsR[lo+1], ',')
		}
	}
	dst[len(dst)-1] = ']'
	return dst
}
