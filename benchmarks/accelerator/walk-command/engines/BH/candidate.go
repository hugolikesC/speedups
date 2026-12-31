// Package engine answers offline queries on deterministic costed workflows.
package engine

import "math/big"

// Vertex and request links are one based. Zero ends a list.
type links struct {
	seen, child, sibling, query int32
}

type point struct {
	state  int
	before int64
}

const shortLimit = 64
const nativeSteps int64 = (1<<63 - 1) / 1_000_000

// For a tiny request the bounded local trace can avoid all graph setup.
// At the first repeated vertex the stored prefixes cover a complete lap.
func short(next []int, cost []int64, v, t int, trail *[shortLimit]point) (int, int64) {
	var total int64
	for i := 0; i < t; i++ {
		for j := 0; j < i; j++ {
			if trail[j].state == v {
				laps, rem := (t-j)/(i-j), (t-j)%(i-j)
				end := trail[j+rem]
				return end.state, end.before + int64(laps)*(total-trail[j].before)
			}
		}
		trail[i] = point{v, total}
		total += cost[v]
		v = next[v]
	}
	return v, total
}

// path and lap are sums of at most one traversal. Only the final product
// can exceed int64. scratch belongs to this Solve call and never escapes.
func finish(out, scratch *big.Int, steps, path, laps, lap int64) {
	if laps == 0 || lap == 0 {
		out.SetInt64(path)
	} else if steps <= nativeSteps {
		out.SetInt64(path + laps*lap)
	} else {
		out.SetInt64(laps)
		out.Mul(out, scratch.SetInt64(lap))
		out.Add(out, scratch.SetInt64(path))
	}
}

// Solve returns a terminal state and a separately mutable sum per request.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	states := make([]int, len(queries))
	sums := make([]*big.Int, len(queries))
	bank := make([]big.Int, len(queries))
	words := make([]big.Word, 2*len(queries))
	var scratch big.Int
	var trail [shortLimit]point

	var graph []links
	var older []int32
	var roots []int
	reached := 0
	for i, request := range queries {
		// Capacity clipping prevents writes through one answer from reaching
		// its neighbors. math/big can still grow an answer independently.
		end := 2*i + 2
		out := bank[i].SetBits(words[end-2 : end : end])
		sums[i] = out
		x, t := int(request[0]), request[1]
		switch {
		case t == 0:
			states[i] = x
			continue
		case t == 1:
			states[i] = next[x]
			out.SetInt64(cost[x])
			continue
		case next[x] == x:
			states[i] = x
			finish(out, &scratch, t, 0, t, cost[x])
			continue
		case t <= 8 || (t <= shortLimit && t*t*int64(len(queries)) <= int64(len(next))):
			// Extra short traces on sparse batches have at most n pair
			// comparisons combined, even if none finds a repeat.
			dest, sum := short(next, cost, x, int(t), &trail)
			states[i] = dest
			out.SetInt64(sum)
			continue
		}

		if graph == nil {
			graph = make([]links, len(next))
			older = make([]int32, len(queries))
		}
		stamp := int32(i + 1)
		older[i] = graph[x].query
		graph[x].query = stamp
		if graph[x].seen != 0 {
			continue
		}

		// Each new path either finds its own cycle or joins an existing
		// component. Record the reverse edge while discovering each vertex.
		v := x
		for graph[v].seen == 0 {
			reached++
			w := next[v]
			graph[v].seen = stamp
			graph[v].sibling = graph[w].child
			graph[w].child = int32(v + 1)
			v = w
		}
		if graph[v].seen == stamp {
			roots = append(roots, v)
		}
	}

	// A cycle and one of its incoming paths cannot occupy more vertices
	// than the number reached. All components share this single workspace.
	route := make([]point, reached)
	for _, root := range roots {
		length := 0
		var lap int64
		for v := root; ; {
			route[length] = point{v, lap}
			length++
			lap += cost[v]
			v = next[v]
			if v == root {
				break
			}
		}
		predecessor := route[length-1].state
		for phase := 0; phase < length; phase++ {
			anchor := route[phase]
			v, depth := anchor.state, 0
			var tail int64
			for {
				// route[length:] holds the reverse path, nearest root first.
				for id := graph[v].query; id != 0; {
					i := int(id - 1)
					id = older[i]
					steps := queries[i][1]
					remaining := steps - int64(depth)
					if remaining < 0 {
						target := route[length+depth-int(steps)-1]
						states[i] = target.state
						sums[i].SetInt64(tail - target.before)
						continue
					}
					cycles := remaining / int64(length)
					offset := int(remaining - cycles*int64(length))
					j := phase + offset
					base := tail - anchor.before
					if j >= length {
						j -= length
						base += lap
					}
					states[i] = route[j].state
					finish(sums[i], &scratch, steps, base+route[j].before, cycles, lap)
				}
				graph[v].query = 0

				// Consume one child link at a time. The only cycle edge in
				// this reverse tree comes from the anchor's predecessor.
				if head := graph[v].child; head != 0 {
					u := int(head - 1)
					graph[v].child = graph[u].sibling
					if u == predecessor {
						continue
					}
					tail += cost[u]
					route[length+depth] = point{u, tail}
					depth++
					v = u
				} else {
					if depth == 0 {
						break
					}
					tail -= cost[v]
					v = next[v]
					depth--
				}
			}
			predecessor = anchor.state
		}
	}
	return states, sums
}
