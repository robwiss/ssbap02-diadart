import base64, os

CHART_PNG = "/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/mag_catch_fix/dart_velocity_chart_clean.png"
DEST_DIR = "/mnt/c/Users/rob/Documents/CAD/SSBAP02_Black"

with open(CHART_PNG, "rb") as f:
    chart_b64 = base64.b64encode(f.read()).decode("ascii")

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SSBAP02 Black — Dart Velocities &amp; Design Changes Guide</title>
<style>
  :root {{
    --bg: #f8fafc;
    --card: #ffffff;
    --ink: #0f172a;
    --muted: #475569;
    --line: #e2e8f0;
    --accent-hot: #7c3aed;
    --accent-pc: #0284c7;
    --accent-petg: #ea580c;
    --accent-pla: #10b981;
    --accent-stock: #64748b;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    background: var(--bg);
    color: var(--ink);
    line-height: 1.55;
    -webkit-font-smoothing: antialiased;
  }}
  .hero {{
    background: linear-gradient(135deg, #0f172a 0%, #1e293b 52%, #3b0764 100%);
    color: #f8fafc;
    padding: 40px 28px 36px;
    border-bottom: 4px solid #a78bfa;
  }}
  .container {{
    max-width: 1520px;
    width: 96%;
    margin: 0 auto;
    padding: 0 20px;
  }}
  .hero-kicker {{
    text-transform: uppercase;
    letter-spacing: 0.12em;
    font-size: 12px;
    font-weight: 700;
    color: #c4b5fd;
    margin-bottom: 8px;
  }}
  .hero h1 {{
    margin: 0 0 10px;
    font-size: 32px;
    font-weight: 800;
    letter-spacing: -0.02em;
  }}
  .hero p {{
    margin: 0;
    max-width: 920px;
    color: #cbd5e1;
    font-size: 15.5px;
  }}
  .meta-bar {{
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-top: 18px;
  }}
  .meta-pill {{
    background: rgba(255,255,255,0.10);
    border: 1px solid rgba(255,255,255,0.16);
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 12.5px;
    color: #e2e8f0;
  }}
  main {{
    padding: 28px 0 56px;
  }}
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 16px;
    margin-bottom: 28px;
  }}
  .kpi {{
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: 14px;
    padding: 18px 20px;
    box-shadow: 0 1px 3px rgba(15,23,42,0.05);
    position: relative;
    overflow: hidden;
  }}
  .kpi::before {{
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0; height: 4px;
  }}
  .kpi.hot::before {{ background: var(--accent-hot); }}
  .kpi.pc::before {{ background: var(--accent-pc); }}
  .kpi.petg::before {{ background: var(--accent-petg); }}
  .kpi.pla::before {{ background: var(--accent-pla); }}
  .kpi.stock::before {{ background: var(--accent-stock); }}
  .kpi-label {{
    font-size: 11.5px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--muted);
  }}
  .kpi-val {{
    font-size: 26px;
    font-weight: 800;
    letter-spacing: -0.02em;
    margin: 4px 0 2px;
    color: var(--ink);
  }}
  .kpi-sub {{
    font-size: 13px;
    color: var(--muted);
  }}
  .card {{
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: 14px;
    padding: 24px 26px;
    margin-bottom: 24px;
    box-shadow: 0 1px 3px rgba(15,23,42,0.05);
  }}
  h2 {{
    margin: 0 0 6px;
    font-size: 20px;
    font-weight: 800;
    letter-spacing: -0.015em;
    color: var(--ink);
  }}
  .section-lead {{
    margin: 0 0 18px;
    color: var(--muted);
    font-size: 14.5px;
  }}
  .chart-wrap {{
    text-align: center;
    padding: 8px 0 4px;
  }}
  .chart-wrap img {{
    width: 100%;
    max-width: 1260px;
    height: auto;
    border-radius: 8px;
  }}
  .table-wrap {{
    overflow-x: auto;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 13.5px;
  }}
  thead th {{
    text-align: left;
    padding: 10px 10px;
    background: #f1f5f9;
    color: #334155;
    font-weight: 700;
    font-size: 11.5px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    border-bottom: 2px solid #cbd5e1;
    line-height: 1.3;
  }}
  tbody td {{
    padding: 10px 10px;
    border-bottom: 1px solid var(--line);
    vertical-align: middle;
  }}
  tbody tr:hover {{
    background: #f8fafc;
  }}
  tr.rec-row {{
    background: #f0f9ff;
  }}
  tr.rec-row:hover {{
    background: #e0f2fe;
  }}
  tr.hot-row {{
    background: #f5f3ff;
  }}
  tr.hot-row:hover {{
    background: #ede9fe;
  }}
  .num {{
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }}
  .strong-v {{
    font-weight: 800;
    font-size: 14.5px;
    color: #0f172a;
  }}
  .badge {{
    display: inline-block;
    padding: 2px 9px;
    border-radius: 999px;
    font-size: 11.5px;
    font-weight: 700;
    letter-spacing: 0.02em;
    white-space: nowrap;
  }}
  .b-hot  {{ background: #ede9fe; color: #5b21b6; border: 1px solid #c4b5fd; }}
  .b-petg {{ background: #ffedd5; color: #9a3412; }}
  .b-pc   {{ background: #e0f2fe; color: #075985; }}
  .b-pla  {{ background: #d1fae5; color: #065f46; }}
  .b-stk  {{ background: #e2e8f0; color: #334155; }}
  .b-star {{ background: #dcfce7; color: #166534; border: 1px solid #86efac; }}
  .b-warn {{ background: #fef3c7; color: #92400e; }}
  .b-plate {{ background: #1e293b; color: #f8fafc; }}
  .change-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(460px, 1fr));
    gap: 16px;
  }}
  .change-item {{
    border: 1px solid var(--line);
    border-radius: 12px;
    padding: 16px 18px;
    background: #fcfdff;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }}
  .change-head {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    flex-wrap: wrap;
  }}
  .change-title {{
    font-size: 15.5px;
    font-weight: 800;
    color: var(--ink);
    margin: 0;
  }}
  .pf-row {{
    font-size: 13.3px;
    line-height: 1.5;
    padding: 8px 11px;
    border-radius: 8px;
  }}
  .pf-prob {{
    background: #fef2f2;
    border-left: 3px solid #ef4444;
    color: #7f1d1d;
  }}
  .pf-fix {{
    background: #f0fdf4;
    border-left: 3px solid #10b981;
    color: #14532d;
  }}
  .pf-tag {{
    font-weight: 800;
    text-transform: uppercase;
    font-size: 11px;
    letter-spacing: 0.05em;
    margin-right: 6px;
  }}
  code {{
    background: rgba(15,23,42,0.06);
    padding: 1px 5px;
    border-radius: 4px;
    font-size: 0.92em;
  }}
  footer {{
    text-align: center;
    color: #64748b;
    font-size: 12.5px;
    margin-top: 12px;
  }}
  @media (max-width: 560px) {{
    .change-grid {{ grid-template-columns: 1fr; }}
  }}
  @media print {{
    body {{ background: white; }}
    .card, .kpi, .change-item {{ box-shadow: none; break-inside: avoid; }}
    .hero {{ padding: 24px 20px; }}
  }}
</style>
</head>
<body>

<header class="hero">
  <div class="container">
    <div class="hero-kicker">SSBAP02 Black &bull; Final Clean Build &amp; Performance Reference</div>
    <h1>Dart Velocities &amp; Design Changes Guide</h1>
    <p>Corotational elastic-plastic FEA velocity benchmarks comparing <strong>Stock PLA</strong> and <strong>Stock PETG</strong> against our full mirror-symmetric <strong>DiaDart</strong> lineup (<strong>PLA</strong>, <strong>PETG</strong>, <strong>Daily PC</strong>, and <strong>Hot Max-Velocity PC</strong>), plus every major upgrade consolidated into <strong>SSBAP02_Black_clean.3mf</strong>.</p>
    <div class="meta-bar">
      <span class="meta-pill">Clean Project: <strong>SSBAP02_Black_clean.3mf</strong></span>
      <span class="meta-pill">10 Plates &bull; 107 Objects</span>
      <span class="meta-pill">Bambu Lab H2D &bull; 0.4&nbsp;mm Nozzle</span>
      <span class="meta-pill">Chamber Baseline: 11.15&nbsp;mm O17 (&mu; = 0.28)</span>
    </div>
  </div>
</header>

<main class="container">

  <section class="kpi-grid">
    <div class="kpi hot">
      <div class="kpi-label">Max Velocity &bull; Plate 10</div>
      <div class="kpi-val">19.3 m/s <span style="font-size:15px;font-weight:600;color:#475569;">(63 fps)</span></div>
      <div class="kpi-sub"><strong>Hot DiaDart PC 9c</strong> &bull; 43 mph &bull; <strong>2.0&times; Stock PLA</strong>, constant-stress sqrt taper, disposable hot send</div>
    </div>
    <div class="kpi pc">
      <div class="kpi-label">Best Daily PC &bull; Plate 8</div>
      <div class="kpi-val">15.1 m/s <span style="font-size:15px;font-weight:600;color:#475569;">(50 fps)</span></div>
      <div class="kpi-sub"><strong>DiaDart PC 11c</strong> &bull; 34 mph &bull; +57% vs Stock PLA, ultra-low 0.20 mm set, high durability</div>
    </div>
    <div class="kpi petg">
      <div class="kpi-label">Best PETG &bull; Plate 7</div>
      <div class="kpi-val">14.2 m/s <span style="font-size:15px;font-weight:600;color:#475569;">(47 fps)</span></div>
      <div class="kpi-sub"><strong>DiaDart PETG 10c</strong> &bull; 32 mph &bull; +48% vs Stock PLA, zero sideways whip, ductile print</div>
    </div>
    <div class="kpi pla">
      <div class="kpi-label">Best PLA &bull; Plate 9</div>
      <div class="kpi-val">13.0 m/s <span style="font-size:15px;font-weight:600;color:#475569;">(43 fps)</span></div>
      <div class="kpi-sub"><strong>DiaDart PLA 12c</strong> &bull; 29 mph &bull; +35% vs Stock PLA, 30% less set (0.84 mm)</div>
    </div>
    <div class="kpi stock">
      <div class="kpi-label">Stock Baselines &bull; PLA / PETG</div>
      <div class="kpi-val">9.6 / 9.2 m/s</div>
      <div class="kpi-sub"><strong>31 / 30 fps</strong> (21 mph) &bull; Stock PLA takes ~1.20 mm set &amp; fades quickly</div>
    </div>
  </section>

  <section class="card">
    <h2>Velocity, Energy &amp; Permanent Set Comparison</h2>
    <p class="section-lead">Left: estimated real-world exit velocity in a tight printed <code>Object_17</code> chamber (11.15&nbsp;mm, &mu; = 0.28) vs. ideal frictionless velocity (dashed). Right: post-first-shot recoverable elastic energy and permanent set across all four DiaDart plates vs. Stock PLA &amp; Stock PETG.</p>
    <div class="chart-wrap">
      <img src="data:image/png;base64,{chart_b64}" alt="SSBAP02 Stock PLA & PETG vs DiaDart PLA, PETG, PC, and Hot PC Chart">
    </div>
  </section>

  <section class="card">
    <h2>Projectile Comparison Matrix</h2>
    <p class="section-lead">Computed via 2D corotational elastic-plastic FEA at full <code>10.55 mm</code> compression stroke (with <code>11.15 mm</code> chamber walls and <code>0.30 N</code> lateral perturbation check) using true STL mass and Bambu X&ndash;Y TDS properties: PLA Basic (<em>E</em> = 2750&nbsp;MPa, &sigma;<sub>yt</sub> &approx; 46&nbsp;MPa), PETG Basic (<em>E</em> = 1950&nbsp;MPa, &sigma;<sub>yt</sub> = 51&nbsp;MPa), PC (<em>E</em> = 2310&nbsp;MPa, &sigma;<sub>yt</sub> = 58&nbsp;MPa, uniaxial break &approx; 3.8%).</p>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Plate</th>
            <th>Projectile Design</th>
            <th>Mat.</th>
            <th>Mass</th>
            <th>Bolt<br>Load</th>
            <th>Rec.<br>Energy</th>
            <th>Strain /<br>Set</th>
            <th>Ideal<br>Exit <em>v</em></th>
            <th>Est. Real<br>Exit <em>v</em></th>
            <th>Gain vs. Stock PLA &amp; Notes</th>
          </tr>
        </thead>
        <tbody>
          <tr class="hot-row">
            <td class="num"><strong>10</strong></td>
            <td><strong>Hot DiaDart PC 9c</strong> <span class="badge b-hot">&#9889; Max Velocity</span><br><span style="color:#475569;font-size:12px;">9-cell constant-stress &radic;taper (0.90/0.48/0.90 mm) &bull; hollowed head &bull; 9.9 mm tail</span></td>
            <td><span class="badge b-pc">PC</span></td>
            <td class="num">0.72 g</td>
            <td class="num">31.4 N</td>
            <td class="num">156.9 N&middot;mm</td>
            <td class="num">4.81% / 0.59 mm</td>
            <td class="num">20.9 m/s</td>
            <td class="num"><span class="strong-v" style="color:#5b21b6;">~19.3 m/s</span><br><span style="color:#475569;font-size:12px;">63 fps &bull; 43 mph</span></td>
            <td><strong>+101% speed (2.0&times;)</strong> &bull; Laser-straight, 1.0 N wall force (0.3% friction loss). Pushed past PC&rsquo;s 3.8% uniaxial limit for max-send disposable shots; dry PC thoroughly (80&nbsp;&deg;C, 8&nbsp;h).</td>
          </tr>
          <tr class="rec-row">
            <td class="num"><strong>8</strong></td>
            <td><strong>DiaDart PC 11c</strong> <span class="badge b-star">&starf; Best Daily PC</span><br><span style="color:#475569;font-size:12px;">11-cell tapered diamond (0.80/0.48/0.74 mm) &bull; 9.9 mm tail</span></td>
            <td><span class="badge b-pc">PC</span></td>
            <td class="num">0.80 g</td>
            <td class="num">20.6 N</td>
            <td class="num">106.8 N&middot;mm</td>
            <td class="num">3.57% / 0.20 mm</td>
            <td class="num">16.3 m/s</td>
            <td class="num"><span class="strong-v">~15.1 m/s</span><br><span style="color:#475569;font-size:12px;">50 fps &bull; 34 mph</span></td>
            <td><strong>+57% speed</strong> (+64% vs PETG stock) &bull; Laser-straight, safely under PC&rsquo;s 3.8% limit, 6&times; less set than Stock PLA for long life</td>
          </tr>
          <tr class="rec-row">
            <td class="num"><strong>7</strong></td>
            <td><strong>DiaDart PETG 10c</strong> <span class="badge b-star">&starf; Best PETG</span><br><span style="color:#475569;font-size:12px;">10-cell uniform diamond (0.70 mm) &bull; 9.9 mm tail</span></td>
            <td><span class="badge b-petg">PETG</span></td>
            <td class="num">0.87 g</td>
            <td class="num">21.3 N</td>
            <td class="num">102.9 N&middot;mm</td>
            <td class="num">4.60% / 0.95 mm</td>
            <td class="num">15.4 m/s</td>
            <td class="num"><span class="strong-v">~14.2 m/s</span><br><span style="color:#475569;font-size:12px;">47 fps &bull; 32 mph</span></td>
            <td><strong>+48% speed</strong> (+54% vs PETG stock) &bull; Laser-straight, 0 N wall drag, ductile everyday print</td>
          </tr>
          <tr class="rec-row">
            <td class="num"><strong>9</strong></td>
            <td><strong>DiaDart PLA 12c</strong> <span class="badge b-star">&starf; Best PLA</span><br><span style="color:#475569;font-size:12px;">12-cell tapered diamond (0.74/0.45/0.70 mm) &bull; 9.9 mm tail</span></td>
            <td><span class="badge b-pla">PLA</span></td>
            <td class="num">0.84 g</td>
            <td class="num">17.0 N</td>
            <td class="num">82.8 N&middot;mm</td>
            <td class="num">3.38% / 0.84 mm</td>
            <td class="num">14.1 m/s</td>
            <td class="num"><span class="strong-v">~13.0 m/s</span><br><span style="color:#475569;font-size:12px;">43 fps &bull; 29 mph</span></td>
            <td><strong>+35% speed</strong> (+41% vs PETG stock) &bull; Laser-straight, 30% less set than Stock PLA; don&rsquo;t leave cocked long-term (PLA creep)</td>
          </tr>
          <tr>
            <td class="num"><em>ref</em></td>
            <td><strong>Stock 10L Spring &mdash; PLA</strong><br><span style="color:#475569;font-size:12px;">Original <code>SSBAP02_Black.3mf</code> (1.20 mm serpentine)</span></td>
            <td><span class="badge b-stk">PLA</span></td>
            <td class="num">0.79 g</td>
            <td class="num">~13.5 N</td>
            <td class="num">~63.0 N&middot;mm</td>
            <td class="num">~3.8% / ~1.20 mm</td>
            <td class="num">~11.6 m/s</td>
            <td class="num"><span class="strong-v">~9.6 m/s</span><br><span style="color:#475569;font-size:12px;">31 fps &bull; 21 mph (fresh)</span></td>
            <td><span class="badge b-warn">Fades w/ use</span> Stiffer than PETG on shot #1, but ~1.20 mm immediate set &amp; fast PLA creep drop velocity toward ~8 m/s</td>
          </tr>
          <tr>
            <td class="num"><em>ref</em></td>
            <td><strong>Stock 10L Spring &mdash; PETG</strong><br><span style="color:#475569;font-size:12px;">Stock geometry printed in PETG Basic</span></td>
            <td><span class="badge b-stk">PETG</span></td>
            <td class="num">0.80 g</td>
            <td class="num">11.2 N</td>
            <td class="num">58.2 N&middot;mm</td>
            <td class="num">2.39% / 0.13 mm</td>
            <td class="num">11.1 m/s</td>
            <td class="num"><span class="strong-v">~9.2 m/s</span><br><span style="color:#475569;font-size:12px;">30 fps &bull; 21 mph typ.</span></td>
            <td>Holds shape much better than Stock PLA (0.13 mm set), but wide 11.07 mm S-bend drags in tight chambers (7.9&ndash;10.5 m/s)</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>

  <section class="card">
    <h2>Major Design Changes &amp; Engineering Rationale</h2>
    <p class="section-lead">All tested upgrades are consolidated directly into the 10 plates of <code>SSBAP02_Black_clean.3mf</code>&mdash;no duplicate stock parts, no dead-end experimental springs, and 100% drop-in compatible with the standard blaster frame.</p>
    <div class="change-grid">

      <div class="change-item">
        <div class="change-head">
          <h3 class="change-title">1. Material-Tuned Mirror-Symmetric <code>DiaDart</code> Lineup</h3>
          <div><span class="badge b-plate">Plates 7&ndash;10</span> <span class="badge b-hot">Hot PC</span> <span class="badge b-pc">PC</span> <span class="badge b-petg">PETG</span> <span class="badge b-pla">PLA</span></div>
        </div>
        <div class="pf-row pf-prob"><span class="pf-tag">Problem</span>Stock serpentine S-bends have 5 bends on one side and 4 on the other, generating sideways shear and torque on release that makes fast flat projectiles slap the barrel and hook hard left or right.</div>
        <div class="pf-row pf-fix"><span class="pf-tag">Change</span>Replaced S-bends with a 100% mirror-symmetric rounded-diamond double-helix (<code>0.00 N</code> sideways shear, zero wedging), tailored to each polymer: <strong>PETG (P7)</strong> uses 10 uniform <code>0.70 mm</code> cells; <strong>Daily PC (P8)</strong> uses 11 tapered <code>0.80/0.48/0.74 mm</code> cells (<code>3.57%</code> strain, <code>0.20 mm</code> set); <strong>PLA (P9)</strong> uses 12 tapered <code>0.74/0.45/0.70 mm</code> cells (less set than Stock PLA, +35% faster); and <strong>Hot PC (P10)</strong> applies the exact <em>constant-stress square-root moment-arm law</em> <code>t(y) = max(0.48, 0.90&middot;&radic;(|y&minus;b/2|/(b/2)))</code> across 9 cells plus a weight-relieved hollowed arrowhead (<code>0.72 g</code>) to double stock velocity (<code>~19.3 m/s</code> / 63&nbsp;fps) with only <code>0.59 mm</code> set.</div>
      </div>

      <div class="change-item">
        <div class="change-head">
          <h3 class="change-title">2. Anti-Snag 9.90&nbsp;mm Rail-Glider Dart Tail</h3>
          <div><span class="badge b-plate">Plates 7&ndash;10</span> <span class="badge b-star">Works on Old Mags</span></div>
        </div>
        <div class="pf-row pf-prob"><span class="pf-tag">Problem</span>The magazine catch window in the back of <code>Object_1</code> is <code>8.40 &times; 5.00 mm</code> (required for the <code>8.00 mm</code> latch tooth). Early DiaDart tails (<code>6.6 / 5.8 mm</code>) were narrower than the hole, letting darts drop into it and snag while feeding.</div>
        <div class="pf-row pf-fix"><span class="pf-tag">Change</span>Widened all four DiaDart rear bolt-pusher bars to <code>9.90 mm</code> (<code>&plusmn;4.95 mm</code>) with slim <code>0.76&ndash;0.78 mm</code> rounded outer wings. This straddles the <code>8.40 mm</code> hole with <code>+0.75 mm</code> solid rail support per side, clears cell #0 cleanly at full compression (<code>+0.11 to +0.28 mm</code>), and fixes feeding even in already-printed magazines.</div>
      </div>

      <div class="change-item">
        <div class="change-head">
          <h3 class="change-title">3. Heavy-Duty One-Piece PLA Bolt &amp; Charging Handle</h3>
          <div><span class="badge b-plate">Plate 2</span> <span class="badge b-pla">PLA</span></div>
        </div>
        <div class="pf-row pf-prob"><span class="pf-tag">Problem</span>Loading <code>17&ndash;31 N</code> DiaDarts stressed the slender 3-piece stock bolt assembly (<code>Object_8</code> rod + <code>Object_1</code> knob + <code>Object_11</code> locking pin).</div>
        <div class="pf-row pf-fix"><span class="pf-tag">Change</span>Replaced all three stock bolt pieces with one monolithic flat-printed PLA bolt + ergonomic charging paddle (<code>8</code> walls, <code>100%</code> infill, zero supports) on Plate 2. Retains the exact <code>4.12 mm</code> front nose entering <code>Object_17</code> (<code>Z = 73.0 &rarr; 77.12</code>) and a <code>4.10 &times; 4.50 mm</code> slot neck that retracts clear behind the magwell wall (<code>Z = 38.42 &lt; 38.80</code>), giving a <code>3.6&ndash;4.4&times;</code> safety factor at <code>21 N</code> and <code>2.5&ndash;3.0&times;</code> even on the <code>31.4 N</code> Hot PC dart.</div>
      </div>

      <div class="change-item">
        <div class="change-head">
          <h3 class="change-title">4. High-Neutral-Torque Trigger Return Spring &amp; Crisp Trigger</h3>
          <div><span class="badge b-plate">Plates 3 &amp; 4</span> <span class="badge b-petg">PETG</span> <span class="badge b-pla">PLA</span></div>
        </div>
        <div class="pf-row pf-prob"><span class="pf-tag">Problem</span>Stock <code>Object_4</code> fit loosely in its notches and barely pushed the trigger up at rest, allowing stiffer dart heads to slide straight past the catch on load.</div>
        <div class="pf-row pf-fix"><span class="pf-tag">Change</span>Redesigned <code>Object_4</code> (Plate 4, PETG) with properly fitted stubs and strong upward neutral preload torque so the trigger resets positively every cycle, and dropped <code>Object_2_crisp_trigger</code> directly into Plate 3&rsquo;s white accent assembly (<code>4</code> wall loops) in place of the stock trigger.</div>
      </div>

      <div class="change-item">
        <div class="change-head">
          <h3 class="change-title">5. Upright Zero-Support Magazine &amp; Wide-Band Follower</h3>
          <div><span class="badge b-plate">Plates 1, 3 &amp; 6</span> <span class="badge b-pla">PLA</span></div>
        </div>
        <div class="pf-row pf-prob"><span class="pf-tag">Problem</span>Printing <code>Object_1</code> on its side required messy internal supports, the #10 rubber-band channels were too tight to hold bands, and the inside edges of the catch hole were sharp <code>90&deg;</code> ledges.</div>
        <div class="pf-row pf-fix"><span class="pf-tag">Change</span>Replaced the sideways magazine on Plate 1 (and kept a spare set on Plate 6) with the upright upside-down <code>Object_1</code> (feed lips on bed, <code>10 mm</code> outer brim, <strong>zero supports</strong>): widened top #10 band pocket (<code>0.80 &rarr; 1.95 mm</code>) + <code>0.40 mm</code> retention barb, widened side grooves (<code>1.40 &rarr; 2.40 mm</code>) and follower slots (<code>1.2 &rarr; 2.2 mm</code> on both Plate 3 and Plate 6), plus <code>0.45 mm &times; 45&deg;</code> internal anti-snag chamfers on the catch hole while preserving its crisp <code>0.55 mm</code> outer <code>90&deg;</code> catch lip.</div>
      </div>

      <div class="change-item">
        <div class="change-head">
          <h3 class="change-title">6. Smooth Straight-Bore Barrel &amp; Cleaned Pin Set</h3>
          <div><span class="badge b-plate">Plates 1 &amp; 5</span> <span class="badge b-pla">PLA</span></div>
        </div>
        <div class="pf-row pf-prob"><span class="pf-tag">Problem</span>Tight/stepped barrel geometry risked rubbing dart flanks on exit, and earlier project edits accumulated 3 extra duplicate <code>Object_15</code> pins plus an obsolete bolt-knob pin on the Pins plate.</div>
        <div class="pf-row pf-fix"><span class="pf-tag">Change</span>Replaced stock <code>Object_19</code> on Plate 1 directly with the drop-in <code>Object_19_StraightBarrel</code> (<code>12.8 &times; 5.40 mm</code> smooth straight bore), and cleaned Plate 5 down to the exact 4 needed pins (<code>1&times; Object_15</code>, <code>1&times; Object_3</code>, <code>2&times; Object_12</code>).</div>
      </div>

    </div>
  </section>

  <section class="card">
    <h2>Complete 10-Plate Map &mdash; <code>SSBAP02_Black_clean.3mf</code></h2>
    <p class="section-lead">Everything needed to print a complete upgraded blaster, spare clip, and DiaDarts in PLA, PETG, Daily PC, or Hot Max-Velocity PC&mdash;zero leftover experimental plates.</p>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Plate</th>
            <th>Plate Name</th>
            <th>Filament</th>
            <th>Parts &amp; Key Settings</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td class="num"><strong>1</strong></td>
            <td><strong>Main body &amp; upright mag</strong></td>
            <td><span class="badge b-pla">PLA Yellow (Slot 4)</span></td>
            <td>11 parts: Receiver (<code>Object_18</code>), chamber (<code>Object_17</code>), <strong>upright zero-support <code>Object_1</code> mag</strong> (10&nbsp;mm brim), <strong><code>Object_19_StraightBarrel</code></strong>, sights &amp; trim (stock bolt rod removed).</td>
          </tr>
          <tr>
            <td class="num"><strong>2</strong></td>
            <td><strong>Grip &amp; heavy-duty bolt</strong></td>
            <td><span class="badge b-pla">PLA Teal (Slot 1)</span></td>
            <td>5 parts: Grip (<code>Object_16</code>), lock rails (<code>Object_25/26</code>), mag baseplate (<code>Object_27</code>), and <strong><code>HeavyDuty_Bolt_PLA</code></strong> (8 walls, 100% infill, zero supports; stock bolt knob removed).</td>
          </tr>
          <tr>
            <td class="num"><strong>3</strong></td>
            <td><strong>Trigger, mag catch &amp; accents</strong></td>
            <td><span class="badge b-pla">PLA White / Orange (Slots 2 &amp; 5)</span></td>
            <td><code>Object_21</code> barrel screw + 5-part <code>Assembly</code> (4 walls) with <strong><code>Object_2_crisp_trigger</code></strong>, <strong>wide-band follower</strong>, mag catch (<code>Object_13</code>), and accent trim.</td>
          </tr>
          <tr>
            <td class="num"><strong>4</strong></td>
            <td><strong>Trigger return spring (PETG)</strong></td>
            <td><span class="badge b-petg">PETG Red (Slot 3)</span></td>
            <td>Upgraded high-neutral-torque <strong><code>Object_4</code></strong> (6 walls, concentric) + <code>Object_14</code>.</td>
          </tr>
          <tr>
            <td class="num"><strong>5</strong></td>
            <td><strong>Pins</strong></td>
            <td><span class="badge b-pla">PLA Yellow (Slot 4)</span></td>
            <td>Exact 4 needed pins: <code>1&times; Object_15</code> (19.5&nbsp;mm), <code>1&times; Object_3</code> (10&nbsp;mm), <code>2&times; Object_12</code> (8.5&nbsp;mm) with 5&nbsp;mm outer brim.</td>
          </tr>
          <tr>
            <td class="num"><strong>6</strong></td>
            <td><strong>spare clip</strong></td>
            <td><span class="badge b-pla">PLA (Slots 1, 2, 4)</span></td>
            <td>By-object spare magazine kit: wide-band follower, <code>Object_27</code> baseplate, and upright zero-support chamfered <code>Object_1</code> mag.</td>
          </tr>
          <tr class="rec-row">
            <td class="num"><strong>7</strong></td>
            <td><strong>Straight Dart PETG &mdash; 10-cell Diamond</strong></td>
            <td><span class="badge b-petg">PETG Red (Slot 3)</span></td>
            <td>20&times; <strong><code>DiaDart_PETG_10c</code></strong> (9.90&nbsp;mm anti-snag tail, Arachne, 4 walls, concentric top/bottom).</td>
          </tr>
          <tr class="rec-row">
            <td class="num"><strong>8</strong></td>
            <td><strong>Straight Dart PC &mdash; 11-cell Tapered Diamond</strong></td>
            <td><span class="badge b-pc">PC (Slot 6)</span></td>
            <td>20&times; <strong><code>DiaDart_PC_11c</code></strong> (daily PC, <code>3.57%</code> strain, <code>0.20 mm</code> set, Arachne, 4 walls; dry PC at 80&nbsp;&deg;C for 8&nbsp;h).</td>
          </tr>
          <tr class="rec-row">
            <td class="num"><strong>9</strong></td>
            <td><strong>Straight Dart PLA &mdash; 12-cell Tapered Diamond</strong></td>
            <td><span class="badge b-pla">PLA Teal (Slot 1)</span></td>
            <td>20&times; <strong><code>DiaDart_PLA_12c</code></strong> (12-cell tapered <code>0.74/0.45/0.70</code>, 9.90&nbsp;mm anti-snag tail, Arachne, 4 walls, concentric).</td>
          </tr>
          <tr class="hot-row">
            <td class="num"><strong>10</strong></td>
            <td><strong>Hot DiaDart PC &mdash; 9-cell Max-Velocity Diamond</strong></td>
            <td><span class="badge b-hot">PC (Slot 6)</span></td>
            <td>20&times; <strong><code>DiaDart_HotPC_9c</code></strong> (9-cell constant-stress &radic;taper <code>0.90/0.48/0.90</code>, hollowed head, 9.90&nbsp;mm tail, Arachne, 4 walls; disposable max-send ~19.3&nbsp;m/s).</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>

  <footer>
    SSBAP02 Black Clean Build Archive &bull; Verified with 2D corotational elastic-plastic FEA &amp; Bambu Studio H2D CLI slicing
  </footer>

</main>
</body>
</html>
"""

md = """# SSBAP02 Black — Dart Velocities & Design Changes Guide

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

### 5. Upright Zero-Support Magazine & Wide-Band Follower (Plates 1, 3 & 6)
- **Problem:** Printing `Object_1` on its side required messy internal supports, the `#10` rubber-band channels were too tight to hold bands, and the inside edges of the catch hole were sharp `90°` ledges.
- **Change:** Replaced Plate 1's sideways magazine (and kept a spare set on Plate 6) with the upright upside-down `Object_1` (feed lips on bed, `10 mm` outer brim, **zero supports**), widened the top `#10` band pocket (`0.80 → 1.95 mm`) with a `0.40 mm` retention barb, widened side grooves (`1.40 → 2.40 mm`) and follower slots (`1.2 → 2.2 mm` on both Plate 3 and Plate 6), and added `0.45 mm × 45°` internal anti-snag chamfers on the catch hole while keeping its crisp `0.55 mm` outer `90°` catch lip.

### 6. Smooth Straight-Bore Barrel & Cleaned Pin Set (Plates 1 & 5)
- **Problem:** Tight/stepped barrels risked rubbing dart flanks on exit, and earlier edits left 3 extra duplicate `Object_15` pins plus an obsolete bolt-knob pin on the Pins plate.
- **Change:** Replaced stock `Object_19` on Plate 1 directly with `Object_19_StraightBarrel` (`12.8 × 5.40 mm` smooth straight bore), and cleaned Plate 5 down to the exact 4 needed pins (`1× Object_15`, `1× Object_3`, `2× Object_12`).

---

## Complete 10-Plate Map — `SSBAP02_Black_clean.3mf`

| Plate | Name | Filament | Contents |
| :---: | --- | --- | --- |
| **1** | Main body & upright mag | PLA Yellow (Slot 4) | 11 parts: Receiver (`O18`), chamber (`O17`), **upright zero-support `O1` mag** (`10 mm` brim), **`O19_StraightBarrel`**, sights & trim |
| **2** | Grip & heavy-duty bolt | PLA Teal (Slot 1) | 5 parts: Grip (`O16`), lock rails (`O25/O26`), baseplate (`O27`), **`HeavyDuty_Bolt_PLA`** (`8` walls, `100%` infill, zero supports) |
| **3** | Trigger, mag catch & accents | PLA White / Orange (Slots 2 & 5) | `O21` barrel screw + 5-part `Assembly` (`4` walls) with **`O2_crisp_trigger`**, **wide-band follower**, mag catch (`O13`), & trim |
| **4** | Trigger return spring (PETG) | PETG Red (Slot 3) | Upgraded high-neutral-torque **`Object_4`** (`6` walls, concentric) + `Object_14` |
| **5** | Pins | PLA Yellow (Slot 4) | Exact 4 needed pins: `1× Object_15` (`19.5 mm`), `1× Object_3` (`10 mm`), `2× Object_12` (`8.5 mm`) |
| **6** | spare clip | PLA (Slots 1, 2, 4) | By-object spare magazine kit: wide-band follower, `Object_27` baseplate, upright zero-support chamfered `Object_1` mag |
| **7** | Straight Dart PETG — 10-cell Diamond | PETG Red (Slot 3) | 20× **`DiaDart_PETG_10c`** (`9.90 mm` anti-snag tail, Arachne, 4 walls, concentric) |
| **8** | Straight Dart PC — 11-cell Tapered Diamond | PC (Slot 6) | 20× **`DiaDart_PC_11c`** (daily PC, `3.57%` strain, `0.20 mm` set, Arachne, 4 walls; dry PC `80 °C`, `8 h`) |
| **9** | Straight Dart PLA — 12-cell Tapered Diamond | PLA Teal (Slot 1) | 20× **`DiaDart_PLA_12c`** (12-cell tapered `0.74/0.45/0.70`, `9.90 mm` anti-snag tail, Arachne, 4 walls, concentric) |
| **10** | Hot DiaDart PC — 9-cell Max-Velocity Diamond | PC (Slot 6) | 20× **`DiaDart_HotPC_9c`** (9-cell constant-stress √taper `0.90/0.48/0.90`, hollowed head, `9.90 mm` tail, Arachne, 4 walls; disposable max-send `~19.3 m/s`) |
"""

html_path = os.path.join(DEST_DIR, "SSBAP02_Dart_Velocities.html")
md_path = os.path.join(DEST_DIR, "SSBAP02_Dart_Velocities.md")
with open(html_path, "w", encoding="utf-8") as f:
    f.write(html)
with open(md_path, "w", encoding="utf-8") as f:
    f.write(md)

print(f"Wrote {html_path} ({os.path.getsize(html_path):,} bytes)")
print(f"Wrote {md_path} ({os.path.getsize(md_path):,} bytes)")
