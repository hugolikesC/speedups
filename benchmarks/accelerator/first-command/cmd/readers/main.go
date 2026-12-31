// Command readers compares typed readers on exactly the same input bytes.
package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"fmt"
	"math/rand"
	"os"
	"reflect"
	"slices"
	stepAA "speedups.local/first/readers/step/AA"
	stepAE "speedups.local/first/readers/step/AE"
	stepAM "speedups.local/first/readers/step/AM"
	stepAN "speedups.local/first/readers/step/AN"
	stepAS "speedups.local/first/readers/step/AS"
	stepAY "speedups.local/first/readers/step/AY"
	stepBD "speedups.local/first/readers/step/BD"
	stepBH "speedups.local/first/readers/step/BH"
	stepD "speedups.local/first/readers/step/D"
	stepG "speedups.local/first/readers/step/G"
	stepR "speedups.local/first/readers/step/R"
	stepV "speedups.local/first/readers/step/V"
	sumAA "speedups.local/first/readers/sum/AA"
	sumAE "speedups.local/first/readers/sum/AE"
	sumAM "speedups.local/first/readers/sum/AM"
	sumAN "speedups.local/first/readers/sum/AN"
	sumAS "speedups.local/first/readers/sum/AS"
	sumAY "speedups.local/first/readers/sum/AY"
	sumBD "speedups.local/first/readers/sum/BD"
	sumBH "speedups.local/first/readers/sum/BH"
	sumD "speedups.local/first/readers/sum/D"
	sumG "speedups.local/first/readers/sum/G"
	sumR "speedups.local/first/readers/sum/R"
	sumV "speedups.local/first/readers/sum/V"
	"speedups.local/query/schema"
	stepbase "speedups.local/steps/command"
	"time"
)

type stepReader func([]byte) ([]int64, [][][]int64, int64, bool)
type sumReader func([]byte, []string) ([][][4]int64, bool)

var names = []string{"red", "blue"}
var labels = []string{"Base", "D", "G", "R", "V", "AA", "AE", "AM", "AN", "AS", "AY", "BD", "BH"}
var sum = []sumReader{nil, sumD.Read, sumG.Read, sumR.Read, sumV.Read, sumAA.Read, sumAE.Read, sumAM.Read, sumAN.Read, sumAS.Read, sumAY.Read, sumBD.Read, sumBH.Read}
var step = []stepReader{nil, stepD.Read, stepG.Read, stepR.Read, stepV.Read, stepAA.Read, stepAE.Read, stepAM.Read, stepAN.Read, stepAS.Read, stepAY.Read, stepBD.Read, stepBH.Read}

type Case struct {
	Kind, Name, Case, Hash string
	Raw                    []byte
	Expected               json.RawMessage
}

type Record struct {
	Kind, Name, Case, Hash string
	Size                   int
	Valid                  bool
	Order                  []string
	Times                  []int64
}

func check(c Case, idx int, valid bool) int64 {
	var elapsed time.Duration
	var ok bool
	if c.Kind == "sum" {
		var want [][][4]int64
		if valid {
			if err := json.Unmarshal(c.Expected, &want); err != nil {
				panic(err)
			}
		}
		if idx == 0 {
			q := schema.Query{Names: names}
			in := bytes.NewReader(c.Raw)
			start := time.Now()
			value, err := q.Read(in)
			elapsed = time.Since(start)
			ok = err == nil
			if valid {
				b, _ := json.Marshal(value)
				if !bytes.Equal(b, c.Expected) {
					panic("table value")
				}
			}
		} else {
			fn := sum[idx]
			start := time.Now()
			value, success := fn(c.Raw, names)
			elapsed = time.Since(start)
			ok = success
			if valid && !reflect.DeepEqual(value, want) {
				panic("wrong table")
			}
		}
	} else {
		var state []int64
		var sched [][][]int64
		var ticks int64
		if idx == 0 {
			in := bytes.NewReader(c.Raw)
			start := time.Now()
			job, err := stepbase.Read(in)
			elapsed = time.Since(start)
			state, sched, ticks, ok = job.State, job.Schedule, job.Ticks, err == nil
		} else {
			fn := step[idx]
			start := time.Now()
			state, sched, ticks, ok = fn(c.Raw)
			elapsed = time.Since(start)
		}
		if valid {
			b, _ := json.Marshal([]any{state, sched, ticks})
			if !bytes.Equal(b, c.Expected) {
				panic("wrong schedule")
			}
		}
	}
	if ok != valid {
		panic("acceptance mismatch")
	}
	return elapsed.Nanoseconds()
}

func one(c Case, index, pass int) Record {
	valid := string(c.Expected) != "null"
	r := Record{Kind: c.Kind, Name: c.Name, Case: c.Case, Hash: c.Hash, Size: len(c.Raw), Valid: valid}
	raw := bytes.Clone(c.Raw)
	rnd := rand.New(rand.NewSource(659113 + int64(index)))
	blocks := 1
	if valid {
		blocks = 5
	}
	var order []int
	for j := 0; j < blocks; j++ {
		order = append(order, rnd.Perm(len(labels))...)
	}
	if pass == 2 {
		slices.Reverse(order)
	}
	var method string
	defer func() {
		if err := recover(); err != nil {
			panic(fmt.Sprintf("%s %s %s %s %v", c.Kind, c.Name, c.Case, method, err))
		}
	}()
	for _, k := range order {
		method = labels[k]
		t := check(c, k, valid)
		if !bytes.Equal(raw, c.Raw) || names[0] != "red" || names[1] != "blue" {
			panic("mutation")
		}
		r.Order = append(r.Order, method)
		r.Times = append(r.Times, t)
	}
	return r
}

func main() {
	if len(os.Args) != 2 || (os.Args[1] != "1" && os.Args[1] != "2") {
		panic("pass 1 or 2 required")
	}
	pass := int(os.Args[1][0] - '0')
	var inputs []Case
	scan := bufio.NewScanner(os.Stdin)
	scan.Buffer(nil, 16<<20)
	for scan.Scan() {
		var c Case
		if err := json.Unmarshal(scan.Bytes(), &c); err != nil {
			panic(err)
		}
		inputs = append(inputs, c)
	}
	if err := scan.Err(); err != nil {
		panic(err)
	}
	if len(inputs) != 192 {
		panic("expected 192 cases")
	}
	enc := json.NewEncoder(os.Stdout)
	ids := rand.New(rand.NewSource(529375)).Perm(192)
	if pass == 2 {
		slices.Reverse(ids)
	}
	for _, i := range ids {
		if err := enc.Encode(one(inputs[i], i, pass)); err != nil {
			panic(err)
		}
	}
}
