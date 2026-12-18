import os, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

OUT = "/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/mag_catch_fix"
os.makedirs(OUT, exist_ok=True)

# 6-way comparison: Stock PETG, Stock PLA, DiaDart PLA (P9), DiaDart PETG (P7), DiaDart PC (P8), Hot DiaDart PC (P10)
data = [
    # label, short_lbl, mat, v_real, v_ideal, F_N, U_rec, mass_g, d_set
    ("Stock 10L · PETG\n(baseline)",         "Stock\nPETG",       "StkPETG",  9.2, 11.1,  11.2,  58.2, 0.80, 0.13),
    ("Stock 10L · PLA\n(original file*)",    "Stock\nPLA*",       "StkPLA",   9.6, 11.6,  13.5,  63.0, 0.79, 1.20),
    ("DiaDart PLA 12c ★\n(Plate 9)",         "DiaDart\nPLA (P9)", "DiaPLA",  13.0, 14.05, 17.0,  82.8, 0.84, 0.84),
    ("DiaDart PETG 10c ★\n(Plate 7)",        "DiaDart\nPETG (P7)","DiaPETG", 14.2, 15.35, 21.3, 102.9, 0.87, 0.95),
    ("DiaDart PC 11c ★\n(Plate 8)",          "DiaDart\nPC (P8)",  "DiaPC",   15.1, 16.33, 20.6, 106.8, 0.80, 0.20),
    ("Hot DiaDart PC 9c ⚡\n(Plate 10)",      "Hot Dia\nPC (P10)", "HotPC",   19.3, 20.85, 31.4, 156.9, 0.72, 0.59),
]

colors = {
    "StkPETG": "#64748b",
    "StkPLA":  "#94a3b8",
    "DiaPLA":  "#10b981",
    "DiaPETG": "#ea580c",
    "DiaPC":   "#0284c7",
    "HotPC":   "#7c3aed",
}

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#cbd5e1",
    "axes.linewidth": 0.9,
})

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.4, 5.6), gridspec_kw={"width_ratios": [1.32, 1.0]})
fig.patch.set_facecolor("white")

# --- Panel A: Exit Velocity horizontal bar chart ---
y = np.arange(len(data))
labels = [d[0] for d in data]
v_real = [d[3] for d in data]
v_ideal = [d[4] for d in data]
cols = [colors[d[2]] for d in data]

ax1.barh(y, v_ideal, height=0.60, color=cols, alpha=0.22, edgecolor=cols, linewidth=1.0, linestyle="--",
         label="Ideal frictionless velocity")
ax1.barh(y, v_real, height=0.60, color=cols, alpha=0.93, edgecolor="#0f172a", linewidth=0.8,
         label="Est. real-world exit velocity (11.15 mm chamber)")

# Highlight DiaDart zone (rows 2..5)
ax1.axhspan(1.5, 5.55, color="#f0f9ff", zorder=0)
ax1.axhline(1.5, color="#94a3b8", ls=":", lw=1.0)
ax1.text(28.4, 3.05, "MIRROR-SYMMETRIC\nZERO SIDEWAYS WHIP\nUP TO 2× STOCK SPEED", fontsize=7.6, fontweight="bold",
         color="#4c1d95", ha="right", va="center",
         bbox=dict(boxstyle="round,pad=0.38", facecolor="#ede9fe", edgecolor="#c4b5fd", lw=0.9))

for i, (vr, vi) in enumerate(zip(v_real, v_ideal)):
    fps = vr * 3.28084
    mph = vr * 2.23694
    ax1.text(vr - 0.35, i, f"{vr:.1f} m/s", va="center", ha="right", color="white", fontweight="bold", fontsize=9.0)
    extra = "  (fresh; fades w/ set)" if i == 1 else ""
    ax1.text(vi + 0.32, i, f"{fps:.0f} fps ({mph:.0f} mph){extra}", va="center", ha="left",
             color="#3b0764" if i == 5 else "#334155",
             fontweight="bold" if i == 5 else "normal", fontsize=8.4)

ax1.set_yticks(y)
ax1.set_yticklabels(labels, fontsize=9.1, color="#0f172a")
ax1.set_xlabel("Exit Velocity (m/s)", fontsize=10, fontweight="bold", color="#1e293b")
ax1.set_title("Exit Velocity: Stock (PLA & PETG) vs. DiaDart Lineup", fontsize=12.2, fontweight="bold", color="#0f172a", pad=12)
ax1.set_xlim(0, 29.0)
ax1.set_ylim(-0.6, 5.6)
ax1.grid(axis="x", color="#e2e8f0", lw=0.8, zorder=0)
ax1.set_axisbelow(True)
ax1.spines["top"].set_visible(False)
ax1.spines["right"].set_visible(False)
ax1.legend(loc="upper center", bbox_to_anchor=(0.48, -0.15), ncol=2, frameon=True,
           facecolor="#f8fafc", edgecolor="#cbd5e1", fontsize=8.4)

# --- Panel B: Recoverable Energy & Permanent Set ---
x = np.arange(len(data))
u_vals = [d[6] for d in data]
set_vals = [d[8] for d in data]
short_lbls = [d[1] for d in data]

ax2.bar(x, u_vals, width=0.58, color=cols, alpha=0.92, edgecolor="#0f172a", linewidth=0.8, zorder=3)
for i, (u, ds) in enumerate(zip(u_vals, set_vals)):
    ax2.text(i, u + 3.5, f"{u:.0f}\nN·mm", ha="center", va="bottom", fontsize=8.3, fontweight="bold", color="#0f172a", linespacing=1.05)
    ax2.text(i, u * 0.44, f"Set:\n{ds:.2f}", ha="center", va="center", fontsize=7.8, fontweight="bold",
             color="white" if i != 1 else "#991b1b",
             bbox=dict(boxstyle="round,pad=0.22", facecolor=(0,0,0,0.22) if i != 1 else "#fee2e2", edgecolor="none"))

ax2.set_xticks(x)
ax2.set_xticklabels(short_lbls, fontsize=8.4, color="#0f172a")
ax2.set_ylabel("Recoverable Elastic Energy (N·mm)", fontsize=10, fontweight="bold", color="#1e293b")
ax2.set_title("Stored Energy & First-Shot Permanent Set (mm)", fontsize=12.2, fontweight="bold", color="#0f172a", pad=12)
ax2.set_ylim(0, 185)
ax2.grid(axis="y", color="#e2e8f0", lw=0.8, zorder=0)
ax2.set_axisbelow(True)
ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)
ax2.text(0.5, -0.19, "*Stock PLA takes ~1.20 mm set on shot #1 & creeps if left loaded.",
         transform=ax2.transAxes, ha="center", va="top", fontsize=8.0, style="italic", color="#64748b")

plt.tight_layout(pad=1.6)
chart_path = f"{OUT}/dart_velocity_chart_clean.png"
plt.savefig(chart_path, dpi=180, bbox_inches="tight")
print("Saved", chart_path)
