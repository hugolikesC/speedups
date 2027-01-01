package main

import "math/bits"

const pairsBD = "00010203040506070809" +
	"10111213141516171819" +
	"20212223242526272829" +
	"30313233343536373839" +
	"40414243444546474849" +
	"50515253545556575859" +
	"60616263646566676869" +
	"70717273747576777879" +
	"80818283848586878889" +
	"90919293949596979899"

// Append a singleton in one operation even when the destination is full.
func singleBD(dst []byte, n uint) []byte {
	if n < 10 {
		return append(dst, '[', '0'+byte(n), ']')
	}
	if n < 100 {
		p := n * 2
		return append(dst, '[', pairsBD[p], pairsBD[p+1], ']')
	}
	hi, lo := n/100, 2*(n%100)
	if hi < 10 {
		return append(dst, '[', '0'+byte(hi), pairsBD[lo], pairsBD[lo+1], ']')
	}
	return append(dst, '[', pairsBD[2*hi], pairsBD[2*hi+1], pairsBD[lo], pairsBD[lo+1], ']')
}

// Grow at most once for this row and keep spare capacity for later rows.
func reserveBD(dst []byte, size int) []byte {
	if cap(dst)-len(dst) < size {
		start := len(dst)
		dst = append(dst, make([]byte, size)...)[:start]
	}
	return dst
}

// Include the opening bracket and one separator per ID. Only words
// 0, 1 and 15 cross a decimal boundary (10, 100 and 1000).
func sizeBD(row []uint64, first int) int {
	size := 1
	for i := first; i < len(row); i++ {
		v := row[i]
		count := bits.OnesCount64(v)
		switch {
		case i == 0:
			size += 3*count - bits.OnesCount64(v&((1<<9)-1))
		case i == 1:
			size += 4*count - bits.OnesCount64(v&((1<<35)-1))
		case i < 15:
			size += 4 * count
		case i == 15:
			size += 5*count - bits.OnesCount64(v&((1<<39)-1))
		default:
			size += 5 * count
		}
	}
	return size
}

func appendBD(dst []byte, row []uint64) []byte {
	for len(row) > 0 && row[len(row)-1] == 0 {
		row = row[:len(row)-1]
	}
	if len(row) == 0 {
		return append(dst, '[', ']')
	}
	if len(row) == 1 {
		v := row[0]
		if v&(v-1) == 0 {
			return singleBD(dst, uint(bits.TrailingZeros64(v)+1))
		}
		// All IDs fit in two digits. The first nine need only one.
		if cap(dst)-len(dst) < 1+3*64-9 {
			size := 1 + 3*bits.OnesCount64(v) - bits.OnesCount64(v&((1<<9)-1))
			dst = reserveBD(dst, size)
		}
		dst = append(dst, '[')
		for ; v != 0; v &= v - 1 {
			n := bits.TrailingZeros64(v) + 1
			if n < 10 {
				dst = append(dst, '0'+byte(n), ',')
			} else {
				dst = append(dst, pairsBD[2*n], pairsBD[2*n+1], ',')
			}
		}
	} else {
		first := 0
		for row[first] == 0 {
			first++
		}
		if v := row[first]; first+1 == len(row) && v&(v-1) == 0 {
			return singleBD(dst, uint(first*64+bits.TrailingZeros64(v)+1))
		}
		// Reused buffers can skip counting entirely when even a full
		// bitmap of four-digit IDs fits in the remaining space.
		if cap(dst)-len(dst) < 1+5*64*(len(row)-first) {
			dst = reserveBD(dst, sizeBD(row, first))
		}
		dst = append(dst, '[')
		for i := first; i < len(row); i++ {
			for v := row[i]; v != 0; v &= v - 1 {
				n := uint(i*64 + bits.TrailingZeros64(v) + 1)
				if n >= 100 {
					hi, lo := n/100, 2*(n%100)
					if hi >= 10 {
						dst = append(dst, pairsBD[2*hi], pairsBD[2*hi+1], pairsBD[lo], pairsBD[lo+1], ',')
					} else {
						dst = append(dst, '0'+byte(hi), pairsBD[lo], pairsBD[lo+1], ',')
					}
				} else if n >= 10 {
					dst = append(dst, pairsBD[2*n], pairsBD[2*n+1], ',')
				} else {
					dst = append(dst, '0'+byte(n), ',')
				}
			}
		}
	}
	// A nonempty row ends with exactly one disposable comma.
	dst[len(dst)-1] = ']'
	return dst
}
