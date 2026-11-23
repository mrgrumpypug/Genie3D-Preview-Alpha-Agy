//! Bounded point/plane precision adapter using ArtCraft CADCraft's original LM core.
#[allow(dead_code)]
#[path = "../cadcraft_lm.rs"]
mod cadcraft_lm;
mod curves {
    pub fn not_above(value: f64, limit: f64) -> bool { !value.is_finite() || value <= limit }
}
use serde::Deserialize;
use std::{fs, io::Write};

#[derive(Deserialize)]
struct Request { points: Vec<[f64;3]>, normal: [f64;3], offset: f64, pinned: Vec<usize> }

fn run() -> Result<(),Box<dyn std::error::Error>> {
    let path=std::env::args().nth(1).ok_or("Choose an input document")?;
    let bytes=fs::read(path)?;
    if bytes.len()>128*1024 { return Err("Precision request exceeds budget".into()); }
    let request:Request=serde_json::from_slice(&bytes)?;
    if request.points.is_empty() || request.points.len()>256 || request.pinned.iter().any(|i| *i>=request.points.len()) {
        return Err("Select up to 256 controls for a precision solve".into());
    }
    let n=request.normal;
    if n.iter().any(|v| !v.is_finite()) || (n.iter().map(|v| v*v).sum::<f64>()-1.).abs()>1e-6
        || !request.offset.is_finite() || request.points.iter().flatten().any(|v| !v.is_finite()) {
        return Err("Invalid plane or control values".into());
    }
    let initial:Vec<f64>=request.points.iter().flatten().copied().collect();
    let residual=|x:&[f64],r:&mut Vec<f64>| { for p in x.chunks_exact(3) { r.push(p[0]*n[0]+p[1]*n[1]+p[2]*n[2]-request.offset); } };
    let free:Vec<_>=(0..initial.len()).filter(|i| !request.pinned.contains(&(i/3))).collect();
    let result=cadcraft_lm::solve(&residual,&initial,&free,&vec![1.;initial.len()],1e-10,80);
    if !result.converged { return Err("Pinned controls conflict with the plane; no edit applied".into()); }
    let points:Vec<[f64;3]>=result.x.chunks_exact(3).map(|p| [p[0],p[1],p[2]]).collect();
    std::io::stdout().lock().write_all(&serde_json::to_vec(&points)?)?;
    Ok(())
}
fn main() { if let Err(error)=run() { eprintln!("{error}"); std::process::exit(1); } }
