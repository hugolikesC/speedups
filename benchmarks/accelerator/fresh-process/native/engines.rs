// Six independent algorithms for each batch. The method order is fixed by family.
#[path = "reach/BT/candidate.rs"]
mod reach_0;
#[path = "reach/CI/candidate.rs"]
mod reach_1;
#[path = "reach/D/candidate.rs"]
mod reach_2;
#[path = "reach/AA/candidate.rs"]
mod reach_3;
#[path = "reach/AS/candidate.rs"]
mod reach_4;
#[path = "reach/BJ/candidate.rs"]
mod reach_5;
#[path = "rect/BW/candidate.rs"]
mod rect_0;
#[path = "rect/CO/candidate.rs"]
mod rect_1;
#[path = "rect/R/candidate.rs"]
mod rect_2;
#[path = "rect/AM/candidate.rs"]
mod rect_3;
#[path = "rect/BD/candidate.rs"]
mod rect_4;
#[path = "rect/BP/candidate.rs"]
mod rect_5;
#[path = "span/BU/candidate.rs"]
mod span_0;
#[path = "span/CJ/candidate.rs"]
mod span_1;
#[path = "span/G/candidate.rs"]
mod span_2;
#[path = "span/AE/candidate.rs"]
mod span_3;
#[path = "span/AY/candidate.rs"]
mod span_4;
#[path = "span/BO/candidate.rs"]
mod span_5;
#[path = "text/BY/candidate.rs"]
mod text_0;
#[path = "text/CR/candidate.rs"]
mod text_1;
#[path = "text/V/candidate.rs"]
mod text_2;
#[path = "text/AN/candidate.rs"]
mod text_3;
#[path = "text/BH/candidate.rs"]
mod text_4;
#[path = "text/BQ/candidate.rs"]
mod text_5;

use crate::codec::{Answers, Job};

pub fn run(job: &Job, method: usize) -> Answers {
    match job {
        Job::Rect(data, requests) => Answers::Rect(match method {
            0 => rect_0::solve(data, requests),
            1 => rect_1::solve(data, requests),
            2 => rect_2::solve(data, requests),
            3 => rect_3::solve(data, requests),
            4 => rect_4::solve(data, requests),
            5 => rect_5::solve(data, requests),
            _ => unreachable!(),
        }),
        Job::Text(data, requests) => Answers::Text(match method {
            0 => text_0::solve(data, requests),
            1 => text_1::solve(data, requests),
            2 => text_2::solve(data, requests),
            3 => text_3::solve(data, requests),
            4 => text_4::solve(data, requests),
            5 => text_5::solve(data, requests),
            _ => unreachable!(),
        }),
        Job::Reach(data, requests) => Answers::Reach(match method {
            0 => reach_0::solve(data, requests),
            1 => reach_1::solve(data, requests),
            2 => reach_2::solve(data, requests),
            3 => reach_3::solve(data, requests),
            4 => reach_4::solve(data, requests),
            5 => reach_5::solve(data, requests),
            _ => unreachable!(),
        }),
        Job::Span(data, requests) => Answers::Span(match method {
            0 => span_0::solve(data, requests),
            1 => span_1::solve(data, requests),
            2 => span_2::solve(data, requests),
            3 => span_3::solve(data, requests),
            4 => span_4::solve(data, requests),
            5 => span_5::solve(data, requests),
            _ => unreachable!(),
        }),
    }
}
