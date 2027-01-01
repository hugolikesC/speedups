package main

import "math/bits"

const pairsG = "00010203040506070809" +
	"10111213141516171819" +
	"20212223242526272829" +
	"30313233343536373839" +
	"40414243444546474849" +
	"50515253545556575859" +
	"60616263646566676869" +
	"70717273747576777879" +
	"80818283848586878889" +
	"90919293949596979899"

func digitsG(v uint) (byte, byte) {
	i := v * 2
	return pairsG[i], pairsG[i+1]
}

// Count a comma after each number. The last comma becomes the closing
// bracket. Only the words spanning 10, 100 and 1000 mix digit lengths.
func sizeG(row []uint64) int {
	n := 1
	for i, w := range row {
		if w == 0 {
			continue
		}
		count := bits.OnesCount64(w)
		switch {
		case i == 0:
			n += 3*count - bits.OnesCount64(w&((1<<9)-1))
		case i == 1:
			n += 4*count - bits.OnesCount64(w&((1<<(99-64))-1))
		case i < 15:
			n += 4 * count
		case i == 15:
			n += 5*count - bits.OnesCount64(w&((1<<(999-15*64))-1))
		default:
			n += 5 * count
		}
	}
	return max(n, 2)
}

func oneG(dst []byte, v uint) []byte {
	if v < 10 {
		return append(dst, '0'+byte(v), ',')
	}
	tens, ones := digitsG(v % 100)
	if v < 100 {
		return append(dst, tens, ones, ',')
	}
	if v < 1000 {
		return append(dst, '0'+byte(v/100), tens, ones, ',')
	}
	thousands, hundreds := digitsG(v / 100)
	return append(dst, thousands, hundreds, tens, ones, ',')
}

func appendG(dst []byte, row []uint64) []byte {
	// A sufficiently large reusable buffer needs no counting pass.
	if free := cap(dst) - len(dst); free < 1+5*64*len(row) {
		size := sizeG(row)
		if size == 2 {
			return append(dst, '[', ']')
		}
		if free < size {
			// Keep append's growth policy when several rows share dst.
			dst = append(dst, make([]byte, size)...)[:len(dst)]
		}
	}
	dst = append(dst, '[')
	first := len(dst)
	for i, w := range row {
		base := uint(64*i + 1)
		for w != 0 {
			a := base + uint(bits.TrailingZeros64(w))
			w &= w - 1
			if w == 0 {
				dst = oneG(dst, a)
				break
			}
			b := base + uint(bits.TrailingZeros64(w))
			w &= w - 1

			// Consume two matches with a single append whenever their
			// widths agree. A pair can cross a decimal boundary only once.
			at, ao := digitsG(a % 100)
			bt, bo := digitsG(b % 100)
			switch {
			case a >= 1000:
				ak, ah := digitsG(a / 100)
				bk, bh := digitsG(b / 100)
				dst = append(dst, ak, ah, at, ao, ',', bk, bh, bt, bo, ',')
			case a >= 100 && b < 1000:
				dst = append(dst, '0'+byte(a/100), at, ao, ',', '0'+byte(b/100), bt, bo, ',')
			case a >= 10 && b < 100:
				dst = append(dst, at, ao, ',', bt, bo, ',')
			case b < 10:
				dst = append(dst, ao, ',', bo, ',')
			default:
				dst = oneG(oneG(dst, a), b)
			}
		}
	}
	if len(dst) == first {
		return append(dst, ']')
	}
	dst[len(dst)-1] = ']'
	return dst
}
