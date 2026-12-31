//! Whole-process comparison. Every method uses the same parser and writer.
#![forbid(unsafe_code)]
mod codec;
mod engines;

use std::env;
use std::io::{self, Write};
use std::path::Path;
use std::process::ExitCode;

fn main() -> ExitCode {
    match launch() {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("batch: {e}");
            ExitCode::FAILURE
        }
    }
}

fn launch() -> Result<(), Box<dyn std::error::Error>> {
    let mut args = env::args_os().skip(1);
    let method = args.next().ok_or("expected METHOD FILE")?;
    let input = args.next().ok_or("expected METHOD FILE")?;
    if args.next().is_some() {
        return Err("expected METHOD FILE".into());
    }
    let method = match method.to_str() {
        Some(s) if matches!(s, "0" | "1" | "2" | "3" | "4" | "5") => s.parse::<usize>()?,
        _ => return Err("use method 0 to 5".into()),
    };
    let job = codec::read(Path::new(&input))?;
    let answers = engines::run(&job, method);
    let mut out = io::stdout().lock();
    out.write_all(&answers.pack())?;
    out.flush()?;
    Ok(())
}
