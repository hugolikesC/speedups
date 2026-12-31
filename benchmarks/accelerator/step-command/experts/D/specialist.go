package expert

import (
	"math/big"
	"math/bits"
)

// Advance applies the five-day office mail schedule starting on Monday.
// The six fields and the generator's volume bounds are part of this contract.
func Advance(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	letters, sheets := state[0], state[1]
	packets, contents := state[2], state[3]
	sent, pages := state[4], state[5]

	if weeks := ticks / 5; weeks != 0 {
		// Include the future routing sheet in each packet's page count.
		var weeklyPieces, weeklyPages int64
		for _, day := range schedule {
			incoming := day[2][6]
			weeklyPieces += day[0][6] + incoming
			weeklyPages += day[1][6] + day[3][6] + incoming
		}

		// Dispatch equals opening stock plus arrivals minus closing stock.
		// Every Friday clears both trays before sorting new arrivals.
		// Even 10^15 days at 210 pages per day fit in int64.
		friday := schedule[4]
		packetDelta := packets - friday[2][6]
		sent += weeks*weeklyPieces + (letters - friday[0][6]) + packetDelta
		pages += weeks*weeklyPages + (sheets - friday[1][6]) + (contents - friday[3][6]) + packetDelta
		letters, sheets = friday[0][6], friday[1][6]
		packets, contents = friday[2][6], friday[3][6]
	}

	// Up to four days remain. Dispatch before admitting today's mail.
	for _, day := range schedule[:ticks%5] {
		sent += letters
		pages += sheets
		if day[4][2] != 0 {
			sent += packets
			pages += contents + packets
			packets, contents = 0, 0
		}
		letters, sheets = day[0][6], day[1][6]
		packets += day[2][6]
		contents += day[3][6]
	}

	// Give each integer its own backing space in the returned object.
	var out struct {
		refs   [6]*big.Int
		values [6]big.Int
		words  [6][64 / bits.UintSize]big.Word
	}
	for i, n := range [...]int64{letters, sheets, packets, contents, sent, pages} {
		out.refs[i] = out.values[i].SetBits(out.words[i][:0]).SetInt64(n)
	}
	return out.refs[:]
}
