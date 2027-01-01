package main

import "math/bits"

const pairsBP = "00010203040506070809" + "10111213141516171819" +
	"20212223242526272829" + "30313233343536373839" +
	"40414243444546474849" + "50515253545556575859" +
	"60616263646566676869" + "70717273747576777879" +
	"80818283848586878889" + "90919293949596979899"

// Count a separator for every number. The first separator becomes '['.
// Only words 0, 1 and 15 straddle a change in the number of digits.
// A size of one means there were no numbers, so both brackets are needed.
func sizeBP(row []uint64) int {
	n := 1 + 3*bits.OnesCount64(row[0]) - bits.OnesCount64(row[0]&((1<<9)-1))
	if len(row) < 2 {
		return n
	}
	n += 3*bits.OnesCount64(row[1]) + bits.OnesCount64(row[1]>>35)
	for _, w := range row[2:min(len(row), 16)] {
		n += 4 * bits.OnesCount64(w)
	}
	if len(row) > 15 {
		n += bits.OnesCount64(row[15] >> 39)
		for _, w := range row[16:] {
			n += 5 * bits.OnesCount64(w)
		}
	}
	return n
}

func appendBP(dst []byte, row []uint64) []byte {
	if len(row) == 0 {
		return append(dst, '[', ']')
	}
	start := len(dst)
	room := cap(dst) - start
	// Spare space for the worst case lets reused buffers skip the count.
	if room < 1+5*64*len(row) {
		need := sizeBP(row)
		if need == 1 {
			return append(dst, '[', ']')
		}
		if room < need {
			dst = append(dst, make([]byte, need)...)
		}
	}

	buf := dst[start:cap(dst)]
	pos := 0
	for i, mask := range row {
		if mask == 0 {
			continue
		}
		base := 64*i + 1
		if i < 2 {
			// The first 99 numbers fit in one decimal pair.
			small := mask
			if i == 1 {
				small &= (1 << 35) - 1
			}
			mask &^= small
			for ; small != 0; small &= small - 1 {
				v := uint32(base + bits.TrailingZeros64(small))
				// Unsigned subtraction wraps for a single digit. Its high
				// bit moves the pair left so the comma hides the padding.
				end := pos + 3 - int((v-10)>>31)
				pair := buf[end-2 : end]
				pair[0], pair[1] = pairsBP[2*v], pairsBP[2*v+1]
				buf[pos] = ','
				pos = end
			}
		}
		for ; mask != 0; mask &= mask - 1 {
			v := uint32(base + bits.TrailingZeros64(mask))
			end := pos + 5 - int((v-1000)>>31)
			hi, lo := 2*(v/100), 2*(v%100)
			field := buf[end-4 : end]
			field[0], field[1] = pairsBP[hi], pairsBP[hi+1]
			field[2], field[3] = pairsBP[lo], pairsBP[lo+1]
			// For a three-digit number the comma overwrites the leading zero.
			// For a four-digit number it lands just before the field.
			buf[pos] = ','
			pos = end
		}
	}
	buf[0] = '['
	pos = max(1, pos)
	buf[pos] = ']'
	return dst[:start+pos+1]
}
