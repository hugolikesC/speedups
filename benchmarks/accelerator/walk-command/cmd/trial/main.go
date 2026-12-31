// Command trial separates input reading from walking during selection.
package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"math/big"
	"os"
	"slices"
	"strconv"
	"time"

	eAA "speedups.local/walks/engines/AA"
	eAE "speedups.local/walks/engines/AE"
	eAM "speedups.local/walks/engines/AM"
	eAN "speedups.local/walks/engines/AN"
	eAS "speedups.local/walks/engines/AS"
	eAY "speedups.local/walks/engines/AY"
	eBD "speedups.local/walks/engines/BD"
	eBH "speedups.local/walks/engines/BH"
	eD "speedups.local/walks/engines/D"
	eG "speedups.local/walks/engines/G"
	eR "speedups.local/walks/engines/R"
	eV "speedups.local/walks/engines/V"
	pAA "speedups.local/walks/readers/AA"
	pAE "speedups.local/walks/readers/AE"
	pAM "speedups.local/walks/readers/AM"
	pAN "speedups.local/walks/readers/AN"
	pAS "speedups.local/walks/readers/AS"
	pAY "speedups.local/walks/readers/AY"
	pBD "speedups.local/walks/readers/BD"
	pBH "speedups.local/walks/readers/BH"
	pD "speedups.local/walks/readers/D"
	pG "speedups.local/walks/readers/G"
	pR "speedups.local/walks/readers/R"
	pV "speedups.local/walks/readers/V"
)

type solve func([]int, []int64, [][2]int64) ([]int, []*big.Int)
type read func([]byte) ([]int, []int64, [][2]int64, bool)

var solvers = map[string]solve{
	"sD":  eD.Solve,
	"sG":  eG.Solve,
	"sR":  eR.Solve,
	"sV":  eV.Solve,
	"sAA": eAA.Solve,
	"sAE": eAE.Solve,
	"sAM": eAM.Solve,
	"sAN": eAN.Solve,
	"sAS": eAS.Solve,
	"sAY": eAY.Solve,
	"sBD": eBD.Solve,
	"sBH": eBH.Solve,
}
var readers = map[string]read{
	"rD":  pD.Read,
	"rG":  pG.Read,
	"rR":  pR.Read,
	"rV":  pV.Read,
	"rAA": pAA.Read,
	"rAE": pAE.Read,
	"rAM": pAM.Read,
	"rAN": pAN.Read,
	"rAS": pAS.Read,
	"rAY": pAY.Read,
	"rBD": pBD.Read,
	"rBH": pBH.Read,
}

type problem struct {
	ID         int
	Label, Raw string
	Expected   [][2]string
	Order      []string
}
type reading struct {
	ID    int     `json:"id"`
	Times []int64 `json:"ns"`
}

func run(p *problem) (reading, error) {
	out := reading{ID: p.ID}
	data := []byte(p.Raw)
	var job []json.RawMessage
	var next []int
	var cost []int64
	var queries [][2]int64
	if json.Unmarshal(data, &job) != nil || len(job) != 3 || json.Unmarshal(job[0], &next) != nil || json.Unmarshal(job[1], &cost) != nil || json.Unmarshal(job[2], &queries) != nil || len(p.Expected) != len(queries) {
		return out, errors.New("invalid test input")
	}
	nx, co, qs := slices.Clone(next), slices.Clone(cost), slices.Clone(queries)
	for _, k := range p.Order {
		var ns int64
		if fn := readers[k]; fn != nil {
			start := time.Now()
			n, c, q, ok := fn(data)
			ns = time.Since(start).Nanoseconds()
			if !ok || !slices.Equal(n, nx) || !slices.Equal(c, co) || !slices.Equal(q, qs) || !bytes.Equal(data, []byte(p.Raw)) {
				return out, fmt.Errorf("%s: incorrect input by %s", p.Label, k)
			}
		} else if fn := solvers[k]; fn != nil {
			start := time.Now()
			states, sums := fn(next, cost, queries)
			ns = time.Since(start).Nanoseconds()
			if len(states) != len(qs) || len(sums) != len(qs) || !slices.Equal(next, nx) || !slices.Equal(cost, co) || !slices.Equal(queries, qs) {
				return out, fmt.Errorf("%s: shape or input mutation by %s", p.Label, k)
			}
			for j, want := range p.Expected {
				if sums[j] == nil || strconv.Itoa(states[j]) != want[0] || sums[j].String() != want[1] {
					return out, fmt.Errorf("%s: wrong query %d by %s", p.Label, j, k)
				}
			}
		} else {
			return out, errors.New("unknown solver")
		}
		if ns < 0 {
			return out, errors.New("negative reading")
		}
		out.Times = append(out.Times, ns)
	}
	return out, nil
}

func runAll() error {
	scanner := bufio.NewScanner(os.Stdin)
	scanner.Buffer(make([]byte, 65536), 32<<20)
	encoder := json.NewEncoder(os.Stdout)
	for scanner.Scan() {
		var p problem
		if err := json.Unmarshal(scanner.Bytes(), &p); err != nil {
			return err
		}
		r, err := run(&p)
		if err != nil {
			return fmt.Errorf("job %d: %w", p.ID, err)
		}
		if err := encoder.Encode(r); err != nil {
			return err
		}
	}
	return scanner.Err()
}

func main() {
	if err := runAll(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
