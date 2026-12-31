// Command walk answers one graph with arbitrary signed departure totals.
package main

import (
	"fmt"
	"os"

	"speedups.local/walks/command"
	engine "speedups.local/walks/engines/AA"
)

func main() {
	if err := command.Run(os.Args[1:], os.Stdin, os.Stdout, engine.Solve); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
