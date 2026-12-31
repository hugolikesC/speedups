// Command step reads one local integer update job and prints the final vector.
package main

import (
	"fmt"
	"os"
	"speedups.local/steps/command"
	"speedups.local/steps/solver"
)

func main() {
	if err := command.Run(os.Args[1:], os.Stdin, os.Stdout, solver.Solve); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
