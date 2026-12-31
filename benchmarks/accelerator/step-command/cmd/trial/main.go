// Command trial runs trusted development cases and checks every returned integer.
package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"math/big"
	"os"
	"strconv"
	"time"
)

type complete func([]int64, [][][]int64, int64) ([]*big.Int, bool)
type checked func([]int64, [][][]int64, int64) ([]int64, bool)
type problem struct {
	ID       int
	Label    string
	State    []int64
	Schedule [][][]int64
	Ticks    int64
	Answer   []string
	Order    []string
}
type reading struct {
	ID       int      `json:"id"`
	Times    []int64  `json:"ns"`
	Declined []string `json:"declined"`
}

func run(p *problem, partial bool) (reading, error) {
	result := reading{ID: p.ID, Declined: []string{}}
	declined := map[string]bool{}
	for pos, k := range p.Order {
		var elapsed int64
		success := false
		var vector []string
		if fn := exact[k]; fn != nil {
			start := time.Now()
			values, ok := fn(p.State, p.Schedule, p.Ticks)
			elapsed = time.Since(start).Nanoseconds()
			if !ok {
				return result, fmt.Errorf("%s declined %s", k, p.Label)
			}
			vector = make([]string, len(values))
			for i, value := range values {
				if value == nil || value.BitLen() > 4096 {
					return result, fmt.Errorf("invalid output for %s on %s", k, p.Label)
				}
				vector[i] = value.String()
			}
			success = true
		} else if fn := fast[k]; fn != nil {
			start := time.Now()
			values, ok := fn(p.State, p.Schedule, p.Ticks)
			elapsed = time.Since(start).Nanoseconds()
			if ok {
				vector = make([]string, len(values))
				for i, value := range values {
					vector[i] = strconv.FormatInt(value, 10)
				}
			}
			success = ok
		} else if partial {
			continue
		} else {
			return result, fmt.Errorf("missing engine %s", k)
		}
		if !success {
			if !declined[k] {
				result.Declined = append(result.Declined, k)
			}
			declined[k] = true
		} else {
			if len(vector) != len(p.Answer) {
				return result, fmt.Errorf("%s length on %s", k, p.Label)
			}
			for i, want := range p.Answer {
				if vector[i] != want {
					return result, fmt.Errorf("%s, engine %s, call %d, field %d returned %s, want %s", p.Label, k, pos, i, vector[i], want)
				}
			}
		}
		if elapsed < 0 {
			return result, fmt.Errorf("negative clock reading")
		}
		result.Times = append(result.Times, elapsed)
	}
	return result, nil
}

func runAll() error {
	partial := len(os.Args) == 2 && os.Args[1] == "--partial"
	scanner := bufio.NewScanner(os.Stdin)
	scanner.Buffer(make([]byte, 65536), 8<<20)
	encoder := json.NewEncoder(os.Stdout)
	for scanner.Scan() {
		var p problem
		if err := json.Unmarshal(scanner.Bytes(), &p); err != nil {
			return err
		}
		r, err := run(&p, partial)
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
