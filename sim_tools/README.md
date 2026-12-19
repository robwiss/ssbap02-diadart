# SSBAP02 Black — Simulation, FEA & Parametric CAD Tools Guide

> Companion archive to `SSBAP02_Black_clean.3mf` and `SSBAP02_Dart_Velocities.html`.  
> *Tip: Open `Simulation_Tools_Guide.html` in any web browser for the formatted visual guide.*

---

## Engineering Workflow Overview

Every upgrade in `SSBAP02_Black_clean.3mf` went through a four-stage physics-to-slicer pipeline:

1. **Nonlinear Elastic-Plastic FEA (`solvers/`):** 2D corotational fiber-section beam solvers compress each candidate spring `10.55 mm` and unload it to measure true post-first-shot recoverable energy (`U_rec`), permanent set, peak tensile strain, and compressed envelope width.
2. **Dynamic Chamber & Straightness Simulation (`solvers/`):** Release simulators model tight printed `Object_17` walls (`11.15 mm`, `μ = 0.28`), sideways shear whip, barrel bounce, yaw, and spin to predict realistic exit velocity and shot consistency.
3. **Watertight Parametric CAD (`generators/`):** Shapely + `manifold3d` + `trimesh` scripts export watertight STLs and verify compressed self-clearance and assembly fit against stock receiver/magwell meshes.
4. **3MF Assembly & Slicer Audit (`3mf_pipeline/`):** Automation scripts package the 10-plate project, verified structurally and CLI-sliced in Bambu Studio (H2D, `0.4 mm` nozzle) to inspect Arachne/Classic toolpaths before printing.

---

## How the Simulation Tools Drove the Final Design

1. **Refuting Linear-Elastic Myths (`audit_plastic.py`, `explore_fast_springs.py`):** Linear-elastic models over-predicted plastic spring speed because FDM polymers yield at `1.7–2.6%` strain. Building a 25-fiber asymmetric elastic-plastic solver with Winkler curved-beam kinematics modeled full *load → plastic yield → unload* cycles, revealing true recoverable energy `U_rec` and permanent set across PLA, PETG, and PC.
2. **Diagnosing Sideways Whip & Wall Wedging (`sim_sideways.py`, `mc_straight.py`):** Test shots veered hard left/right and wide 8-leg springs misfired `8/10` times. Dynamic release simulations proved wide coils wedged into tight `11.15 mm` chambers (`160–185 N` wall force), and every serpentine S-bend (5 bends on one side, 4 on the other) creates unavoidable sideways shear & torque on release.
3. **Inventing the Mirror-Symmetric `DiaDart` Diamond Helix (`opt_diadart_pla.py`, `build_diadart_petg_pc_mag.py`):** Generalizing the corotational solver to arbitrary closed-loop 2D beam networks enabled mirror-symmetric rounded-diamond chains with identically `0.00 N` sideways shear and `10.25–10.44 mm` compressed width (`0 N` chamber wall drag).
4. **Constant-Stress Square-Root Tapering & Chamber-Guided Buckling (`opt_hotpc_const_stress.py`, `opt_hotpc_chamber.py`, `build_diadart_hotpc.py`):** Element-by-element strain inspection revealed zero moment at `y = b/2` and peak moment at `y = 0` and `y = b`. Applying the exact constant-stress square-root law `t(y) = max(t_min, t_max·sqrt(|y − b/2|/(b/2)))` plus a hollowed weight-relieved arrowhead and validating stability under a `0.30 N` lateral kick inside `11.15 mm` chamber walls pushed `DiaDart_HotPC_9c` (Plate 10) to **`~19.3 m/s` (`63 fps` / `43 mph`, 2.0× Stock)** with just `0.59 mm` set and `1.0 N` wall force.
5. **High-Neutral-Torque Trigger Return Spring (`opt_object4_corot.py`, `build_strong_object4.py`):** Modeled the exact receiver/trigger slot geometry in corotational FEA to maximize upward catch preload at rest without overstressing PETG at full pull.
6. **Mesh-to-Mesh Fit Verification (`build_heavy_duty_bolt.py`, `build_diadart_petg_pc_mag.py`, `build_mag_upright_follower.py`):** Cross-sectioning against stock receiver (`Object_18`), chamber (`Object_17`), grip (`Object_16`), and mag catch (`Object_13`) verified `HeavyDuty_Bolt_PLA`'s exact `4.12 mm` chamber nose & rear-wall retraction clearance, widened the `#10` rubber-band channels + barb inside the `16 × 38.6 mm` mag envelope, and showed that widening DiaDart tails to `9.90 mm` cleanly straddles the `8.40 mm` mag catch hole.

---

## Tool Catalog

### 1. Core Physics & FEA Solvers (`solvers/`)

| Script | Physics Model & Capabilities | Role in Design |
| --- | --- | --- |
| `solvers/fe.py` | 2D corotational Euler-Bernoulli beam FEA, stock meander generator, penalty wall contact | Foundational solver and stock geometry baseline |
| `solvers/audit_plastic.py` | 21-fiber elastic-plastic Winkler curved-beam load/unload solver | Quantified real recoverable energy `U_rec` & first-shot permanent set |
| `solvers/explore_fast_springs.py` | 25-fiber asymmetric tension/compression yield solver (`σ_yt ≠ σ_yc`) & topology sweep | Established PLA/PETG/PC baselines and tapered meander bounds |
| `solvers/sim_sideways.py` | 2D dynamic chamber/barrel launch simulator (`11.15 mm` chamber, `μ = 0.28`, yaw & spin) | Diagnosed S-bend whip & wall wedging; established realistic exit-velocity model |
| `solvers/mc_straight.py` | Monte Carlo scatter simulator perturbing chamber fit, friction, and eccentricity | Quantified shot-to-shot straightness and sensitivity |
| `solvers/opt_diadart_pla.py` | Closed-loop 2D network corotational elastic-plastic FEA + Shapely inter-cell gap check | Optimized the 12-cell tapered `DiaDart_PLA_12c` |
| `solvers/opt_hotpc_const_stress.py` | Symmetric constant-stress √taper (`t(y) ∝ sqrt(|y − b/2|)`) + backtracking Newton-Raphson | Unlocked uniform-strain high-energy diamond arches for Hot PC |
| `solvers/opt_hotpc_chamber.py` | Elastic-plastic network FEA inside `11.15 mm` penalty walls + `0.30 N` lateral kick & friction integral | Proved `DiaDart_HotPC_9c` buckling stability (`1.0 N` wall force, `0.3%` friction loss) |
| `solvers/opt_magspring_corot.py` | Vectorized tangent-predictor 2D corotational elastic-plastic FEA + Winkler & coil-gap check | Engineered 11-leg full-width `MagSpring_PETG` (`0.43–2.06 N`, `0.000%` plastic strain, 17-dart capacity) |

### 2. Parametric CAD & Verification Generators (`generators/`)

| Script | Output Part(s) | Summary |
| --- | --- | --- |
| `generators/build_diadart_petg_pc_mag.py` | `DiaDart_PETG_10c` (P7), `DiaDart_PC_11c` (P8), chamfered upright `Object_1` (P1/P6) | Builds PETG/PC DiaDarts with `9.90 mm` anti-snag tails, verifies compressed gaps, and generates the upright zero-support chamfered magazine |
| `generators/build_diadart_pla.py` | `DiaDart_PLA_12c` (P9) | Builds 12-cell tapered PLA DiaDart (`0.74/0.45/0.70 mm`, `9.90 mm` tail) + FEA & gap verification |
| `generators/build_diadart_hotpc.py` | `DiaDart_HotPC_9c` (P10) | Builds 9-cell constant-stress √taper Hot PC DiaDart (`0.90/0.48/0.90 mm`, hollowed head, `9.90 mm` tail, `0.722 g`) + chamber FEA verification |
| `generators/build_heavy_duty_bolt.py` | `HeavyDuty_Bolt_PLA` (P2) | Builds monolithic one-piece flat-printed PLA bolt + charging paddle with stroke verification against `O17`/`O18` |
| `generators/opt_object4_corot.py` & `build_strong_object4.py` | `Object_4` (P4) | Optimizes and builds the high-neutral-torque PETG trigger return spring |
| `generators/build_crisp_trigger.py` | `Object_2_crisp_trigger` (P3) | Generates the drop-in crisp-release trigger matched to Plate 3's assembly |
| `generators/build_straight_barrel.py` | `Object_19_StraightBarrel` (P1) | Machines the clean `12.8 × 5.40 mm` smooth straight bore into `Object_19` |
| `generators/build_mag_upright_follower.py` | `Object_1_follower_wide` (P1/P3/P6) | Widens follower `#10` rubber-band channels (`1.2 → 2.2 mm`) & side slots (`1.0 → 1.3 mm`) |
| `generators/build_bandfree_mag.py` | `MagSpring_PETG` (P4), `Follower_SpringLoad` (P3/P6), `Object_1_mag_bandfree` (P1/P6) | Builds the complete watertight band-free magazine system (11-leg spring, compliant squeeze-latch follower, and `45°` quick-load catch nubs) + 17-dart assembly verification |

### 3. 3MF Assembly & Reporting Pipeline (`3mf_pipeline/`)

| Script | Purpose |
| --- | --- |
| `3mf_pipeline/make_clean_3mf.py` | Consolidates extracted `spec.json` into the clean plate layout while preserving per-object slicer settings |
| `3mf_pipeline/make_chart_clean.py` | Generates the 180-DPI velocity + stored-energy/permanent-set comparison chart |
| `3mf_pipeline/write_docs.py` | Builds the self-contained `SSBAP02_Dart_Velocities.html` and `SSBAP02_Dart_Velocities.md` |
| `3mf_pipeline/update_bandfree_3mf.py` | Integrates `MagSpring_PETG` (2× on P4), `Follower_SpringLoad` (P3/P6), and `Object_1_mag_bandfree` (P1/P6) into `SSBAP02_Black_clean.3mf` |

---

## Material Constants (Bambu X–Y TDS)

| Material | Flexural Modulus `E` | Tensile Yield `σ_yt` | Comp. Yield `σ_yc` | Density `ρ` | Notes |
| --- | :---: | :---: | :---: | :---: | --- |
| **Bambu PLA Basic** | `2750 MPa` | `46 MPa` | `66 MPa` | `1.24 g/cm³` | High stiffness; yields ~1.7% strain; creeps if left cocked |
| **Bambu PETG Basic** | `1950 MPa` | `51 MPa` | `62 MPa` | `1.25 g/cm³` | Ductile up to ~5% bending strain |
| **Bambu PC** | `2310 MPa` | `58 MPa` | `78 MPa` | `1.20 g/cm³` | Break limit ~3.8%; highest resilience & lowest set (<3.6% strain) |

## Setup & Usage

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

*Note: Several scripts reference original scratch paths for template STLs and output verification PNGs; adjust the `base` / `OUT` path constants at the top of a script before running standalone.*
