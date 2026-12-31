package expert

import (
	"math/big"
	"math/bits"
)

// At most 120 clips plus a final remainder shorter than 12 clips.
const maxGallery = 131

type answer struct {
	value big.Int
	words [64 / bits.UintSize]big.Word
}

// Every generated lap is within 131*42 seconds. Also support the full
// signed cost range on the same graph shapes without narrowing the total.
func (a *answer) set(base, laps, drift int64) *big.Int {
	z := a.value.SetBits(a.words[:0])
	if laps == 0 || (-8192 <= drift && drift <= 8192) {
		// At most 10^15 laps and at most 262 million seconds of adjustment.
		return z.SetInt64(base + laps*drift)
	}
	z.Mul(big.NewInt(laps), big.NewInt(drift))
	return z.Add(z, big.NewInt(base))
}

// A sparse batch can reuse a single trace without indexing the catalogue.
// Within a gallery the low bytes of catalogue numbers are distinct.
type trace struct {
	where  [256]uint8
	path   [maxGallery]int
	prefix [maxGallery + 1]int64
}

func (w *trace) walk(next []int, cost []int64, x int, t int64, out *answer) (int, *big.Int) {
	count := 0
	for int64(count) < t {
		first := int(w.where[byte(x)])
		// Check both the live length and the clip to reject stale slots.
		if first < count && w.path[first] == x {
			length := int64(count - first)
			remaining := t - int64(first)
			target := first + int(remaining%length)
			lap := w.prefix[count] - w.prefix[first]
			return w.path[target], out.set(w.prefix[target], remaining/length, lap)
		}
		w.where[byte(x)] = uint8(count)
		w.path[count] = x
		w.prefix[count+1] = w.prefix[count] + cost[x]
		count++
		x = next[x]
	}
	return x, out.set(w.prefix[count], 0, 0)
}

// A route records a tail leading to a particular phase of a highlights loop.
// Its adjustment is the tail cost minus the prefix before that phase.
type route struct {
	offset int32
	adjust int32
	depth  uint8
	period uint8
	phase  uint8
}

type cue struct {
	clip   int32
	before int32
}

type catalogue struct {
	routes []route
	tours  []cue
	path   [maxGallery]int
}

// Discover each unindexed clip once, stopping at a known route or a repeat.
func (c *catalogue) discover(next []int, cost []int64, x int) route {
	path := &c.path
	count := 0
	for c.routes[x].period == 0 {
		if mark := c.routes[x].depth; mark != 0 {
			first := int(mark) - 1
			offset := int32(len(c.tours))
			period := uint8(count - first)
			var prefix int32
			for j, clip := range path[first:count] {
				c.tours = append(c.tours, cue{int32(clip), prefix})
				c.routes[clip] = route{offset: offset, adjust: -prefix, period: period, phase: uint8(j)}
				prefix += int32(cost[clip])
			}
			// A sentinel stores the total drift after a complete lap.
			c.tours = append(c.tours, cue{before: prefix})
			count = first
			break
		}
		path[count] = x
		count++
		// With period zero, depth temporarily holds the one-based position.
		c.routes[x].depth = uint8(count)
		x = next[x]
	}
	r := c.routes[x]
	for count > 0 {
		count--
		clip := path[count]
		r.depth++
		r.adjust += int32(cost[clip])
		c.routes[clip] = r
	}
	return r
}

func (c *catalogue) lookup(next []int, cost []int64, x int, t int64, out *answer) (int, *big.Int) {
	r := c.routes[x]
	if r.period == 0 {
		r = c.discover(next, cost, x)
	}
	if t < int64(r.depth) {
		// Both endpoints have the same eventual loop entry. The two
		// adjustments differ by the drift of the requested tail prefix.
		for ; t > 0; t-- {
			x = next[x]
		}
		return x, out.set(int64(r.adjust)-int64(c.routes[x].adjust), 0, 0)
	}
	steps := t - int64(r.depth) + int64(r.phase)
	period := int64(r.period)
	offset := int(r.offset)
	target := c.tours[offset+int(steps%period)]
	lap := c.tours[offset+int(period)].before
	base := int64(r.adjust) + int64(target.before)
	return int(target.clip), out.set(base, steps/period, int64(lap))
}

// Solve returns the next clip and signed drift after each preview.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	final := make([]int, len(queries))
	sums := make([]*big.Int, len(queries))
	output := make([]answer, len(queries))
	var small trace
	var index catalogue
	sparse := len(queries)*maxGallery < len(next)
	// Tours have at least five clips except in a smaller one-gallery guide.
	short := int64(min(5, len(next)))
	for i, query := range queries {
		x, t := int(query[0]), query[1]
		switch {
		case t <= short:
			var drift int64
			for ; t > 0; t-- {
				drift += cost[x]
				x = next[x]
			}
			final[i], sums[i] = x, output[i].set(drift, 0, 0)
		case sparse:
			final[i], sums[i] = small.walk(next, cost, x, t, &output[i])
		default:
			if index.routes == nil {
				index.routes = make([]route, len(next))
				index.tours = make([]cue, 0, len(next)/2+6)
			}
			final[i], sums[i] = index.lookup(next, cost, x, t, &output[i])
		}
	}
	return final, sums
}
