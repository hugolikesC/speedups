//! Standalone batch runner. The default path is a single file argument.
#![forbid(unsafe_code)]
mod codec;
mod engines;
mod planner;

use std::env;
use std::io::{self, Write};
use std::path::Path;
use std::process::ExitCode;

fn main() -> ExitCode {
    match launch() {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("speedups-batch: {e}");
            ExitCode::FAILURE
        }
    }
}

fn launch() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<_> = env::args_os().skip(1).collect();
    let (method, file) = match args.as_slice() {
        [file] => ("auto", file),
        [mode, file] => (mode.to_str().ok_or("invalid mode")?, file),
        _ => return Err("usage: speedups-batch [auto|0..5] FILE".into()),
    };
    if args.len() == 1 && file == "--help" {
        println!("speedups-batch [auto|0..5] FILE\nRead an SB01 batch. Write the binary answers to standard output.\nExamples and encoding are in FORMAT.md.");
        return Ok(());
    }
    let job = codec::read(Path::new(file))?;
    let answers = match method {
        "auto" => planner::solve(&job),
        "0" | "1" | "2" | "3" | "4" | "5" => engines::run(&job, method.parse()?),
        _ => return Err("choose auto or an integer from 0 to 5".into()),
    };
    let mut out = io::stdout().lock();
    out.write_all(&answers.pack())?;
    out.flush()?;
    Ok(())
}
