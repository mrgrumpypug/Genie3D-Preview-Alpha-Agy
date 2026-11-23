//! Bounded native evaluator using Truck's NURBS implementation.
//! Canonical document data, never Truck memory layouts, crosses the process boundary.
use serde::{Deserialize, Serialize};
use std::{env, fs, process};
use std::io::Write;
use truck_geometry::prelude::*;

#[derive(Deserialize)]
struct Patch {
    id: String,
    knots_u: Vec<f64>,
    knots_v: Vec<f64>,
    controls: Vec<Vec<[f64; 3]>>,
    weights: Vec<Vec<f64>>,
}

#[derive(Deserialize)]
struct Request { patches: Vec<Patch>, parameters: Vec<[f64; 2]> }

#[derive(Serialize)]
struct Evaluated { id: String, positions: Vec<[f64; 3]> }

fn run() -> std::result::Result<(), Box<dyn std::error::Error>> {
    let args: Vec<_> = env::args().collect();
    if args.len() != 3 { return Err("Usage: genie-surface-kernel input.json output.json".into()); }
    let bytes = fs::read(&args[1]).map_err(|e| format!("Read {}: {e}", args[1]))?;
    if bytes.len() > 32 * 1024 * 1024 { return Err("Surface request exceeds 32 MiB".into()); }
    let request: Request = serde_json::from_slice(&bytes)?;
    if request.patches.len() > 4096 || request.parameters.len() > 65536
        || request.patches.len().saturating_mul(request.parameters.len()) > 262144 {
        return Err("Surface evaluation work limit exceeded".into());
    }
    let mut results = Vec::with_capacity(request.patches.len());
    for patch in request.patches {
        let nu = patch.controls.len();
        let nv = patch.controls.first().map_or(0, Vec::len);
        if !(2..=32).contains(&nu) || !(2..=32).contains(&nv)
            || patch.controls.iter().any(|r| r.len() != nv)
            || patch.weights.len() != nu || patch.weights.iter().any(|r| r.len() != nv) {
            return Err("Invalid control grid".into());
        }
        let valid_knots = |knots: &[f64], n: usize| -> bool {
            let Some(degree) = knots.len().checked_sub(n + 1) else { return false; };
            (1..=8).contains(&degree) && degree < n && knots.iter().all(|k| k.is_finite())
                && knots.windows(2).all(|w| w[0] <= w[1]) && knots[degree] < knots[n]
        };
        if !valid_knots(&patch.knots_u, nu) || !valid_knots(&patch.knots_v, nv) {
            return Err("Invalid surface knot vectors".into());
        }
        let mut poles = Vec::with_capacity(nu);
        for (i, row) in patch.controls.iter().enumerate() {
            let mut points = Vec::with_capacity(nv);
            for (j, p) in row.iter().enumerate() {
                let w = patch.weights[i][j];
                if !w.is_finite() || w <= 0.0 || p.iter().any(|x| !x.is_finite()) {
                    return Err("Non-finite surface controls or invalid weights".into());
                }
                points.push(Vector4::new(p[0] * w, p[1] * w, p[2] * w, w));
            }
            poles.push(points);
        }
        let du = patch.knots_u.len() - nu - 1;
        let dv = patch.knots_v.len() - nv - 1;
        let domain = [patch.knots_u[du], patch.knots_u[nu], patch.knots_v[dv], patch.knots_v[nv]];
        let surface = NurbsSurface::new(BSplineSurface::new(
            (KnotVec::from(patch.knots_u), KnotVec::from(patch.knots_v)), poles));
        let mut positions = Vec::with_capacity(request.parameters.len());
        for [u, v] in &request.parameters {
            if !u.is_finite() || !v.is_finite() || *u < domain[0] || *u > domain[1] || *v < domain[2] || *v > domain[3] {
                return Err("Surface parameter outside knot domain".into());
            }
            let p = surface.subs(*u, *v);
            if !p.x.is_finite() || !p.y.is_finite() || !p.z.is_finite() { return Err("Non-finite evaluated point".into()); }
            positions.push([p.x, p.y, p.z]);
        }
        results.push(Evaluated { id: patch.id, positions });
    }
    let data = serde_json::to_vec(&results)?;
    if args[2] == "-" { std::io::stdout().lock().write_all(&data)?; }
    else { fs::write(&args[2], data).map_err(|e| format!("Write {}: {e}", args[2]))?; }
    Ok(())
}

fn main() {
    if let Err(error) = run() { eprintln!("{error}"); process::exit(1); }
}
