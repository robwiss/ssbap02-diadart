# SSBAP02 Black — Dart Velocities & Design Changes Guide

> **Clean 3MF Project:** `SSBAP02_Black_clean.3mf` (10 plates, 107 objects, Bambu Lab H2D `0.4 mm` nozzle)  
> **Analysis Baseline:** 2D corotational elastic-plastic FEA at full `10.55 mm` compression stroke (with `11.15 mm` chamber walls & `0.30 N` lateral perturbation check), post-first-shot recoverable energy `U_rec`, and true STL mass.  
> *Tip: Open `SSBAP02_Dart_Velocities.html` in any web browser for the formatted visual report with embedded velocity and permanent-set charts.*

---

## Projectile Velocity Comparison (Stock PLA & Stock PETG vs. DiaDart Lineup)

| Plate | Projectile Design | Material | Mass | Bolt Load | Rec. Energy (`U_rec`) | Peak Strain / Set | Ideal `v` | **Est. Real `v` (`m/s` / `fps` / `mph`)** | Gain vs. Stock PLA & Notes |
| :---: | --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | --- |
| **10** | **Hot DiaDart PC 9c** ⚡ *(9-cell constant-stress √taper `0.90/0.48/0.90`, hollowed head, `9.9 mm` tail)* | **PC** | `0.72 g` | `31.4 N` | `156.9 N·mm` | `4.81%` / `0.59 mm` | `20.9 m/s` | **`~19.3 m/s`** (`63 fps` / `43 mph`) | **+101% speed (2.0×)** · Laser-straight, `1.0 N` wall force (`0.3%` friction loss). Hot disposable max-send; dry PC thoroughly (`80 °C`, `8 h`). |
| **8** | **DiaDart PC 11c** ★ *(11-cell tapered `0.80/0.48/0.74 mm`, `9.9 mm` tail)* | **PC** | `0.80 g` | `20.6 N` | `106.8 N·mm` | `3.57%` / `0.20 mm` | `16.3 m/s` | **`~15.1 m/s`** (`50 fps` / `34 mph`) | **+57% speed** (+64% vs PETG stock) · Best daily PC: safely under 3.8% limit, 6× less set than Stock PLA |
| **7** | **DiaDart PETG 10c** ★ *(10-cell uniform `0.70 mm`, `9.9 mm` tail)* | **PETG** | `0.87 g` | `21.3 N` | `102.9 N·mm` | `4.60%` / `0.95 mm` | `15.4 m/s` | **`~14.2 m/s`** (`47 fps` / `32 mph`) | **+48% speed** (+54% vs PETG stock) · Laser-straight, `0 N` wall drag, ductile everyday print |
| **9** | **DiaDart PLA 12c** ★ *(12-cell tapered `0.74/0.45/0.70 mm`, `9.9 mm` tail)* | **PLA** | `0.84 g` | `17.0 N` | `82.8 N·mm` | `3.38%` / `0.84 mm` | `14.1 m/s` | **`~13.0 m/s`** (`43 fps` / `29 mph`) | **+35% speed** (+41% vs PETG stock) · Laser-straight, 30% less set than Stock PLA; don't leave cocked long-term (PLA creep) |
| *ref* | **Stock 10L Spring — PLA** *(original `SSBAP02_Black.3mf`, `1.20 mm` S-bend)* | **PLA** | `0.79 g` | `~13.5 N` | `~63.0 N·mm` | `~3.8%` / `~1.20 mm` | `~11.6 m/s` | **`~9.6 m/s`** (`31 fps` / `21 mph`, fresh) | Stiffer than PETG on shot #1, but takes `~1.20 mm` immediate set and creeps quickly if left loaded (fading toward `~8 m/s`) |
| *ref* | **Stock 10L Spring — PETG** *(stock `1.20 mm` S-bend printed in PETG)* | **PETG** | `0.80 g` | `11.2 N` | `58.2 N·mm` | `2.39%` / `0.13 mm` | `11.1 m/s` | **`~9.2 m/s`** (`30 fps` / `21 mph` typ.) | Holds shape far better than Stock PLA (`0.13 mm` set), but wide `11.07 mm` S-bend drags in tight chambers (`7.9–10.5 m/s`) |

*Material baseline (Bambu X–Y TDS): PLA Basic `E = 2750 MPa`, `σ_yt ≈ 46 MPa`; PETG Basic `E = 1950 MPa`, `σ_yt = 51 MPa`; PC `E = 2310 MPa`, `σ_yt = 58 MPa`, uniaxial break `≈ 3.8%`.*

---

## Major Design Changes & Engineering Rationale

All tested upgrades are consolidated directly into the 10 plates of `SSBAP02_Black_clean.3mf`—zero duplicate stock parts, zero dead-end experimental springs, and 100% drop-in compatible with the standard blaster frame:

### 1. Material-Tuned Mirror-Symmetric `DiaDart` Lineup (Plates 7–10)
- **Problem:** Serpentine S-bends have 5 bends on one side and 4 on the other, creating sideways shear and torque on release that makes fast flat projectiles slap the barrel and hook hard left or right.
- **Change:** Replaced S-bends with a 100% mirror-symmetric rounded-diamond double-helix (`0.00 N` sideways shear, zero wedging), tuned per polymer:
  - **PETG (Plate 7 — `DiaDart_PETG_10c`):** 10 uniform `0.70 mm` cells (`~14.2 m/s`).
  - **Daily PC (Plate 8 — `DiaDart_PC_11c`):** 11 flank-tapered `0.80/0.48/0.74 mm` cells (`~15.1 m/s` at `3.57%` strain and just `0.20 mm` set).
  - **PLA (Plate 9 — `DiaDart_PLA_12c`):** 12 flank-tapered `0.74/0.45/0.70 mm` cells taming PLA's high stiffness to keep strain (`3.38%`) and permanent set (`0.84 mm`) **30% lower than Stock PLA** while launching **+35% faster** (`~13.0 m/s`).
  - **Hot Max-Velocity PC (Plate 10 — `DiaDart_HotPC_9c`):** Uses the exact **constant-stress square-root moment-arm law** `t(y) = max(0.48, 0.90·sqrt(|y - b/2|/(b/2)))` across 9 cells plus a weight-relieved hollowed arrowhead (`0.722 g`), packing **`156.9 N·mm`** (`2.5×` Stock PLA) to reach **`~19.3 m/s` (`63 fps` / `43 mph`, 2.0× Stock)** with only `0.59 mm` set and `1.0 N` chamber wall force.

### 2. Anti-Snag `9.90 mm` Rail-Glider Dart Tail (Plates 7–10)
- **Problem:** The magazine catch window in `Object_1` is `8.40 × 5.00 mm` (needed for the `8.00 mm` latch tooth). Early DiaDart tails (`6.6 / 5.8 mm`) were narrower than the hole, letting darts drop in and snag while feeding.
- **Change:** Widened all four DiaDart rear bolt-pusher bars to **`9.90 mm` (`±4.95 mm`)** with slim `0.76–0.78 mm` rounded outer wings (`+0.75 mm` solid rail support per side past the `8.40 mm` hole; `+0.11 to +0.28 mm` compressed clearance to cell #0). Fixes catch-hole snags even in already-printed magazines.

### 3. Heavy-Duty One-Piece PLA Bolt & Charging Handle (`HeavyDuty_Bolt_PLA` — Plate 2)
- **Problem:** Loading `17–31 N` DiaDarts stressed the slender 3-piece stock bolt assembly (`Object_8` rod + `Object_1` knob + `Object_11` locking pin).
- **Change:** Replaced all three stock bolt parts with a single monolithic flat-printed PLA bolt + ergonomic charging paddle (`8` walls, `100%` infill, zero supports) on Plate 2. Retains the exact `4.12 mm` front nose extending into `Object_17` compression chamber (`Z = 73.0 → 77.12`) and a `4.10 × 4.50 mm` slot neck that retracts clear behind the magwell wall (`Z = 38.42 < 38.80`), giving a `3.6–4.4×` safety factor at `21 N` and `2.5–3.0×` even at `31.4 N` Hot PC loads.

### 4. High-Neutral-Torque Trigger Return Spring & Crisp Trigger (Plates 3 & 4)
- **Problem:** Stock `Object_4` fit loosely in its notches and barely pushed the trigger up at rest, allowing stiffer dart heads to slide right past the catch on load.
- **Change:** Redesigned `Object_4` (Plate 4, PETG) with properly fitted stubs and strong upward neutral preload torque so the trigger resets positively every cycle, and replaced the stock trigger inside Plate 3's white accent `Assembly` directly with `Object_2_crisp_trigger` (`4` wall loops).

### 5. Band-Free 3D-Printed Magazine Spring & Quick-Load Hold-Open System (Plates 1, 3, 4 & 6)
- **Problem:** `#10` rubber bands stiffen sharply as the magazine fills, making the last few darts hard to load and frequently snapping bands—while printing `Object_1` on its side required messy internal supports and left sharp `90°` internal catch-hole ledges.
- **Change:** Replaced rubber bands with a complete 100% 3D-printed band-free magazine system (while retaining the widened `#10` band channels + barb for backwards compatibility):
  - **`MagSpring_PETG` v3 (Plate 4, 2×, & Plate 12, PETG, Arachne, 4 walls, `2 mm` / `0.35 mm`-gap priming brim):** 11-leg full-width symmetric serpentine spring (`104 × 33 × 8.4 mm`, `0.84 mm` ribbon, `R = 0.82 mm`, `4.15 g`, full-width flat top/bottom bars) resting on `Object_27`'s flat baseplate floor. Dead-linear load curve (`0.33 N` last dart → **`1.67 N` / `0.38 lbf` at 16 darts**, `1.69 N` locked open) with `0.000%` plastic strain (`2.38%` Winkler strain, zero coil-stacking). Detached `0.35 mm`-gap outer priming loop primes PETG cleanly on Plate 12 with zero peeling.
  - **`Follower_SpringLoad` v3 (Plates 3, 6 & 12, PLA, top-face-down, no brim, zero supports):** **100% solid, rigid monolithic follower** (`30.8 × 15.5 × 5.0 mm`, **zero flex-arms or thin slots**) with a solid `2.40 mm` deck, full-length `1.10 mm` anti-tilt rails, and chunky `3.2 × 4.6 mm` solid thumb-lugs (`14.7 mm²` solid PLA per side, recessed inside `±7.75 mm`).
  - **`Object_1_mag_bandfree` v3 (Plates 1, 6 & 12, upright upside-down, `10 mm` brim, zero supports):** Fills in the obsolete top `#10` rubber-band channels & grooves completely solid (2 dead-straight, `2.30 mm` thick continuous feed-lip beams with ~50% more bed contact and effortless brim removal!) and cuts a classic **`.22 LR`-style J-hook lock-notch** straight through both `2.3 mm` solid front rails (`Z = 66.8 mm` ceiling, `1.4 × 1.8 mm` solid upward hook tooth, `45°` self-supporting roof)—pull down, push `+5.4 mm` forward into the J-hook to lock hands-free (100+ N hold!), drop **16 darts** straight in, then tap down & back to release.

### 6. Smooth Straight-Bore Barrel & Cleaned Pin Set (Plates 1 & 5)
- **Problem:** Tight/stepped barrels risked rubbing dart flanks on exit, and earlier edits left 3 extra duplicate `Object_15` pins plus an obsolete bolt-knob pin on the Pins plate.
- **Change:** Replaced stock `Object_19` on Plate 1 directly with `Object_19_StraightBarrel` (`12.8 × 5.40 mm` smooth straight bore), and cleaned Plate 5 down to the exact 4 needed pins (`1× Object_15`, `1× Object_3`, `2× Object_12`).

---

## Complete 10-Plate Map — `SSBAP02_Black_clean.3mf`

| Plate | Name | Filament | Contents |
| :---: | --- | --- | --- |
| **1** | Main body & upright mag | PLA Yellow (Slot 4) | 11 parts: Receiver (`O18`), chamber (`O17`), **upright zero-support `O1_mag_bandfree`** (`10 mm` brim, quick-load catch nubs + chamfers + `#10` channels), **`O19_StraightBarrel`**, sights & trim |
| **2** | Grip & heavy-duty bolt | PLA Teal (Slot 1) | 5 parts: Grip (`O16`), lock rails (`O25/O26`), baseplate (`O27`), **`HeavyDuty_Bolt_PLA`** (`8` walls, `100%` infill, zero supports) |
| **3** | Trigger, mag catch & accents | PLA White / Orange (Slots 2 & 5) | `O21` barrel screw + 5-part `Assembly` (`4` walls) with **`O2_crisp_trigger`**, **`Follower_SpringLoad`** (quick-load squeeze-latch follower), mag catch (`O13`), & trim |
| **4** | Trigger & mag springs (PETG) | PETG Red (Slot 3) | Upgraded high-neutral-torque **`Object_4`** (`6` walls) + `Object_14` + **2× `MagSpring_PETG`** (11-leg band-free mag springs for main & spare clip; Arachne, `4` walls, concentric; `27m 38s`) |
| **5** | Pins | PLA Yellow (Slot 4) | Exact 4 needed pins: `1× Object_15` (`19.5 mm`), `1× Object_3` (`10 mm`), `2× Object_12` (`8.5 mm`) |
| **6** | spare clip | PLA (Slots 1, 2, 4) | By-object spare magazine kit: **`Follower_SpringLoad`** (no brim, zero supports), `Object_27` baseplate, upright zero-support **`Object_1_mag_bandfree`** (`10 mm` brim) |
| **7** | Straight Dart PETG — 10-cell Diamond | PETG Red (Slot 3) | 20× **`DiaDart_PETG_10c`** (`9.90 mm` anti-snag tail, Arachne, 4 walls, concentric) |
| **8** | Straight Dart PC — 11-cell Tapered Diamond | PC (Slot 6) | 20× **`DiaDart_PC_11c`** (daily PC, `3.57%` strain, `0.20 mm` set, Arachne, 4 walls; dry PC `80 °C`, `8 h`) |
| **9** | Straight Dart PLA — 12-cell Tapered Diamond | PLA Teal (Slot 1) | 20× **`DiaDart_PLA_12c`** (12-cell tapered `0.74/0.45/0.70`, `9.90 mm` anti-snag tail, Arachne, 4 walls, concentric) |
| **10** | Hot DiaDart PC — 9-cell Max-Velocity Diamond | PC (Slot 6) | 20× **`DiaDart_HotPC_9c`** (9-cell constant-stress √taper `0.90/0.48/0.90`, hollowed head, `9.90 mm` tail, Arachne, 4 walls; disposable max-send `~19.3 m/s`) |
| **12** | Band-free mag kit (all new parts) | PLA (Slots 2, 4) + PETG (Slot 3) | Single-plate `by object` upgrade kit: **`Follower_SpringLoad`** (no brim), **`MagSpring_PETG`** (Arachne, 4 walls), and **`Object_1_mag_bandfree`** (`10 mm` brim, zero supports; `1h 14m`) |
