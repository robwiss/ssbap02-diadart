# SSBAP-02 DiaDart Upgrades & Physics Toolchain

High-velocity, straight-shooting **mirror-symmetric diamond darts (`DiaDart`)** and drop-in mechanical upgrades for the **SSBAP-02** 3D-printed spring-shot bolt-action blaster, engineered with 2D corotational elastic-plastic FEA and packaged into a clean, print-ready 10-plate Bambu Studio project (**`SSBAP02_Black_clean.3mf`**).

> ### Attribution & Original Creator
> This project is a non-commercial remix built upon the fantastic **SSBAP 02** blaster originally designed by **理基 RIKI** on MakerWorld:  
> **Original Model:** https://makerworld.com/en/models/3004670-ssbap-02#profileId-3373864  
> **Original License:** Creative Commons Attribution-NonCommercial (**CC BY-NC 4.0**) — all 3D model files in this repository remain strictly non-commercial under CC BY-NC 4.0 (see [`LICENSE.md`](LICENSE.md)).

---

**Interactive Reports (GitHub Pages):**
- [Dart Velocities & Design Changes Guide](https://robwiss.github.io/ssbap02-diadart/)
- [Simulation, FEA & Parametric CAD Tools Guide](https://robwiss.github.io/ssbap02-diadart/sim-tools.html)

## Performance Overview

![Exit Velocity and Stored Energy Comparison](assets/dart_velocity_chart.png)

All benchmarks are computed with 2D corotational elastic-plastic FEA at full `10.55 mm` compression stroke inside a tight printed `Object_17` chamber (`11.15 mm`, `μ = 0.28`) using true STL mass and Bambu Lab X–Y TDS properties:

| Plate | Projectile Design | Material | Mass | Bolt Load | Rec. Energy (`U_rec`) | Peak Strain / Set | Ideal `v` | **Est. Real `v`** | Notes |
| :---: | --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | --- |
| **10** | **Hot DiaDart PC 9c** ⚡ *(9c constant-stress √taper, hollowed head)* | **PC** | `0.72 g` | `31.4 N` | `156.9 N·mm` | `4.81%` / `0.59 mm` | `20.9 m/s` | **`~19.3 m/s`** (`63 fps` / `43 mph`) | **2.0× Stock PLA**, laser-straight; hot disposable max-send (dry PC `80 °C`, `8 h`) |
| **8** | **DiaDart PC 11c** ★ *(11c tapered `0.80/0.48/0.74 mm`)* | **PC** | `0.80 g` | `20.6 N` | `106.8 N·mm` | `3.57%` / `0.20 mm` | `16.3 m/s` | **`~15.1 m/s`** (`50 fps` / `34 mph`) | **Best Daily PC** (+57% vs Stock PLA), 6× less set than Stock PLA |
| **7** | **DiaDart PETG 10c** ★ *(10c uniform `0.70 mm`)* | **PETG** | `0.87 g` | `21.3 N` | `102.9 N·mm` | `4.60%` / `0.95 mm` | `15.4 m/s` | **`~14.2 m/s`** (`47 fps` / `32 mph`) | **Best PETG** (+48% vs Stock PLA), ductile & easy to print |
| **9** | **DiaDart PLA 12c** ★ *(12c tapered `0.74/0.45/0.70 mm`)* | **PLA** | `0.84 g` | `17.0 N` | `82.8 N·mm` | `3.38%` / `0.84 mm` | `14.1 m/s` | **`~13.0 m/s`** (`43 fps` / `29 mph`) | **Best PLA** (+35% vs Stock PLA), 30% less set than Stock PLA |
| *ref* | Stock 10L Spring — PLA *(original `SSBAP02_Black.3mf`)* | PLA | `0.79 g` | `~13.5 N` | `~63.0 N·mm` | `~3.8%` / `~1.20 mm` | `~11.6 m/s` | `~9.6 m/s` (`31 fps`, fresh) | Takes ~1.2 mm immediate set & fades with creep |
| *ref* | Stock 10L Spring — PETG | PETG | `0.80 g` | `11.2 N` | `58.2 N·mm` | `2.39%` / `0.13 mm` | `11.1 m/s` | `~9.2 m/s` (`30 fps` typ.) | Wide `11.07 mm` S-bend drags in tight chambers |

---

## Major Design Changes Included in `SSBAP02_Black_clean.3mf`

Every upgrade is 100% drop-in compatible with the standard SSBAP-02 frame (no stretched chambers or frame mods required):

1. **Mirror-Symmetric Diamond Darts (`DiaDart` — Plates 7–10):** Replaces asymmetric serpentine S-bends (which whip sideways and hook left/right) with a 100% mirror-symmetric rounded-diamond double-helix (`0.00 N` sideways shear, near-zero wall drag), tuned separately for PETG, Daily PC, PLA, and Hot Max-Velocity PC (using the exact constant-stress square-root moment-arm law + hollowed weight-relieved arrowhead).
2. **Anti-Snag `9.90 mm` Rail-Glider Dart Tails (Plates 7–10):** Widened rear bolt-pusher bars straddle the `8.40 mm` magazine catch window with `+0.75 mm` solid rail support per side—eliminating catch-hole feeding jams even in stock magazines.
3. **Heavy-Duty One-Piece PLA Bolt (`HeavyDuty_Bolt_PLA` — Plate 2):** Replaces the 3-piece stock bolt (`Object_8` + knob + locking pin) with a monolithic flat-printed PLA bolt & ergonomic charging paddle (`8` walls, `100%` infill, zero supports), retaining the full `4.12 mm` chamber nose and `2.5–4.4×` safety factor up to `31.4 N`.
4. **High-Neutral-Torque Trigger Return Spring & Crisp Trigger (Plates 3 & 4):** Upgraded PETG `Object_4` seats cleanly in its slots with stronger upward preload at rest, paired with `Object_2_crisp_trigger` (`4` walls).
5. **Band-Free 3D-Printed Magazine Spring & `.22 LR` J-Hook Quick-Load System (Plates 1, 3, 4, 6 & 12):** Replaces snapping `#10` rubber bands with an FEA-verified 11-leg full-width PETG serpentine spring (`MagSpring_PETG` v3: `0.33 N` last dart → `1.67 N` / `0.38 lbf` at **16 darts**, `0.000%` plastic strain, zero coil-bind, detached `0.35 mm`-gap PETG priming brim), a **100% solid rigid monolithic follower** (`Follower_SpringLoad` v3: zero flex-arms, chunky `3.2 × 4.6 mm` solid thumb-lugs), and upright zero-support `Object_1_mag_bandfree` v3 with **solidified rubber-band-free feed-lip rails** (+50% bed contact, dead-straight outer edges for instant brim removal!) and a classic **`.22 LR` J-hook lock-notch** (`45°` self-supporting roof, 100+ N hold—pull down, push forward to lock open hands-free, drop 16 darts straight in, tap back to release!) plus `0.45 mm × 45°` internal catch-hole chamfers. All 3 new parts are also bundled on a single `by object` Plate 12.
6. **Smooth Straight-Bore Drop-In Barrel (`Object_19_StraightBarrel` — Plate 1):** Clean `12.8 × 5.40 mm` straight bore that eliminates muzzle rub.

---

## Repository Contents

| Path | Description |
| --- | --- |
| [`SSBAP02_Black_clean.3mf`](SSBAP02_Black_clean.3mf) | Print-ready 10-plate Bambu Studio project (Bambu Lab H2D, `0.4 mm` nozzle, verified & CLI-sliced) |
| [`docs/SSBAP02_Dart_Velocities.md`](docs/SSBAP02_Dart_Velocities.md) | Full Markdown velocity, design-change, and 10-plate print guide |
| [`docs/SSBAP02_Dart_Velocities.html`](docs/SSBAP02_Dart_Velocities.html) | Self-contained visual HTML report (wide viewport, embedded chart) |
| [`sim_tools/`](sim_tools/) | All 22 Python FEA solvers, launch dynamics simulators, parametric CAD generators, and 3MF scripts |
| [`sim_tools/README.md`](sim_tools/README.md) | Documentation of every simulation tool and how it shaped the design |
| [`sim_tools/Simulation_Tools_Guide.html`](sim_tools/Simulation_Tools_Guide.html) | Formatted visual HTML guide to the simulation & CAD toolchain |
| [`LICENSE.md`](LICENSE.md) | Attribution to **理基 RIKI** & CC BY-NC 4.0 / MIT licensing details |
