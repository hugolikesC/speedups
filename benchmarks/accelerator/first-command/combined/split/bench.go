//go:build speedups_study

// Compare the complete outer field reader on the same in-memory lines.
package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"fmt"
	"os"
	"runtime"
	"time"
)

type reader func([]byte) (string, string, []byte, bool)

var readers = []reader{nil, splitD, splitG, splitR, splitV, splitAA, splitAE, splitAM, splitAN, splitAS, splitAY, splitBD, splitBH, splitBJ, splitBO, splitBP, splitBQ, splitBT, splitBU, splitBW, splitBY, splitCI, splitCJ, splitCO, splitCR}
var labels = []string{"Standard", "D", "G", "R", "V", "AA", "AE", "AM", "AN", "AS", "AY", "BD", "BH", "BJ", "BO", "BP", "BQ", "BT", "BU", "BW", "BY", "CI", "CJ", "CO", "CR"}

type part struct {
	command, expr string
	data          []byte
	valid         bool
	fast          bool
}

type entry struct {
	Label    string
	Lines    []string
	Fast     []bool
	Expected []bool
	Plan     []int
}

func fields(fn reader, line []byte) part {
	if fn != nil {
		name, expr, data, ok := fn(line)
		if ok {
			if len(data) == 0 || (data[0] != '[' && data[0] != '{') || !json.Valid(data) {
				return part{}
			}
			return part{name, expr, data, true, true}
		}
	}
	name, expr, data, ok := standardFields(line)
	return part{name, expr, data, ok, false}
}

func equal(a, b part) bool {
	if a.valid != b.valid {
		return false
	}
	if !a.valid {
		return true
	}
	return a.command == b.command && a.expr == b.expr && bytes.Equal(a.data, b.data)
}

func check(name string, fn reader, in entry, inputs [][]byte, want []part) (err string) {
	pos := 0
	defer func() {
		if caught := recover(); caught != nil {
			err = fmt.Sprintf("panic at %s/%d", in.Label, pos)
		}
	}()
	for i, v := range inputs {
		pos = i
		got := fields(fn, v)
		if !equal(got, want[i]) {
			return fmt.Sprintf("mismatch at %s/%d", in.Label, i)
		}
		if name != "Standard" && len(in.Fast) != 0 && in.Fast[i] && !got.fast {
			return fmt.Sprintf("missing compact case at %s/%d", in.Label, i)
		}
		if !bytes.Equal(v, []byte(in.Lines[i])) {
			panic("input mutation")
		}
	}
	return ""
}

func measure(fn reader, lines [][]byte, expect, results []part) int64 {
	start := time.Now()
	for i, data := range lines {
		results[i] = fields(fn, data)
	}
	elapsed := time.Since(start).Nanoseconds()
	for i, v := range results {
		if !equal(v, expect[i]) {
			panic("wrong result")
		}
	}
	return elapsed
}

func main() {
	runtime.GOMAXPROCS(1)
	if len(os.Args) != 2 || (os.Args[1] != "check" && os.Args[1] != "time") {
		panic("expected check or time")
	}
	sc := bufio.NewScanner(os.Stdin)
	sc.Buffer(make([]byte, 65536), 1<<22)
	enc := json.NewEncoder(os.Stdout)
	if err := enc.Encode(labels); err != nil {
		panic(err)
	}
	failed := map[string]string{}
	count := 0
	for sc.Scan() {
		var in entry
		if err := json.Unmarshal(sc.Bytes(), &in); err != nil {
			panic(err)
		}
		inputs := make([][]byte, len(in.Lines))
		want := make([]part, len(inputs))
		for i, line := range in.Lines {
			inputs[i] = []byte(line)
			want[i] = fields(nil, inputs[i])
			if len(in.Expected) > 0 && want[i].valid != in.Expected[i] {
				panic(fmt.Sprintf("reference mismatch at %s/%d", in.Label, i))
			}
		}
		if os.Args[1] == "check" {
			for k, fn := range readers {
				name := labels[k]
				if _, bad := failed[name]; bad {
					continue
				}
				if err := check(name, fn, in, inputs, want); err != "" {
					failed[name] = err
				}
			}
		} else {
			out := make([]part, len(inputs))
			times := make([]int64, len(in.Plan))
			for j, k := range in.Plan {
				times[j] = measure(readers[k], inputs, want, out)
			}
			if err := enc.Encode(times); err != nil {
				panic(err)
			}
		}
		count += len(inputs)
	}
	if err := sc.Err(); err != nil {
		panic(err)
	}
	if err := enc.Encode(failed); err != nil {
		panic(err)
	}
	if err := enc.Encode(count); err != nil {
		panic(err)
	}
}
