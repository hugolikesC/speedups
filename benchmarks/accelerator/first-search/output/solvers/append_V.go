package main

import "math/bits"

const pairsV = "0001020304050607080910111213141516171819" +
	"2021222324252627282930313233343536373839" +
	"4041424344454647484950515253545556575859" +
	"6061626364656667686970717273747576777879" +
	"8081828384858687888990919293949596979899"

// Count one opening bracket and a delimiter per hit. A count of one
// signals an empty array. Only do this pass if capacity might run out.
func sizeV(row []uint64) int {
	// IDs 1..64 have two digits except for the first nine.
	n := 1 + 3*bits.OnesCount64(row[0]) - bits.OnesCount64(row[0]&(1<<9-1))
	if len(row) > 1 {
		// Allow three digits up to 960, correcting for IDs 65..99.
		for _, w := range row[1:min(len(row), 15)] {
			n += 4 * bits.OnesCount64(w)
		}
		n -= bits.OnesCount64(row[1] & (1<<35 - 1))
	}
	if len(row) > 15 {
		// Allow four digits from 961, correcting for IDs 961..999.
		for _, w := range row[15:] {
			n += 5 * bits.OnesCount64(w)
		}
		n -= bits.OnesCount64(row[15] & (1<<39 - 1))
	}
	return n
}

func appendV(dst []byte, row []uint64) []byte {
	start := len(dst)
	free := cap(dst) - start
	// A large existing prefix can rely on ordinary append growth.
	// Otherwise reserve space only when this row could outgrow the buffer.
	if limit := 1 + 64*5*len(row); free < limit && start < 4*limit {
		n := sizeV(row)
		if n == 1 {
			return append(dst, '[', ']')
		}
		if free < n {
			// Keep room for growth when appending many rows to one buffer.
			b := make([]byte, start, start+max(n, start/2))
			copy(b, dst)
			dst = b
		}
	}

	dst = append(dst, '[')
	for block, w := range row {
		for w != 0 {
			// Align a four-bit window to the next hit, even after a gap.
			shift := uint(bits.TrailingZeros64(w)) & 63
			id := uint(block)*64 + shift + 1
			four := (w>>shift)&15 == 15
			if id < 10 {
				a := '0' + byte(id)
				if four && id <= 6 {
					dst = append(dst, a, ',', a+1, ',', a+2, ',', a+3, ',')
					w &^= uint64(15) << shift
				} else {
					dst = append(dst, a, ',')
					w &= w - 1
				}
				continue
			}

			// From 10 onward, four consecutive IDs share a prefix when
			// the first suffix is at most 96. Use one append for all four.
			hi, lo := id/100, id%100*2
			if four && lo <= 2*96 {
				s := pairsV[lo : lo+8]
				switch {
				case hi == 0:
					dst = append(dst, s[0], s[1], ',', s[2], s[3], ',',
						s[4], s[5], ',', s[6], s[7], ',')
				case hi < 10:
					a := '0' + byte(hi)
					dst = append(dst, a, s[0], s[1], ',', a, s[2], s[3], ',',
						a, s[4], s[5], ',', a, s[6], s[7], ',')
				default:
					a, b := pairsV[hi*2], pairsV[hi*2+1]
					dst = append(dst, a, b, s[0], s[1], ',', a, b, s[2], s[3], ',',
						a, b, s[4], s[5], ',', a, b, s[6], s[7], ',')
				}
				w &^= uint64(15) << shift
				continue
			}

			// For a partial window clear only the lowest hit. The next
			// window can then start a new group at any bit position.
			switch {
			case hi == 0:
				dst = append(dst, pairsV[lo], pairsV[lo+1], ',')
			case hi < 10:
				dst = append(dst, '0'+byte(hi), pairsV[lo], pairsV[lo+1], ',')
			default:
				dst = append(dst, pairsV[hi*2], pairsV[hi*2+1], pairsV[lo], pairsV[lo+1], ',')
			}
			w &= w - 1
		}
	}
	if len(dst) == start+1 {
		return append(dst, ']')
	}
	// Replace the final comma so even an exact fit stays in place.
	dst[len(dst)-1] = ']'
	return dst
}
