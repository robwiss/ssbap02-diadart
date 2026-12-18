"""Build and visually verify object4_strong.stl (high-neutral-torque tilted-front-leg trigger return spring):
- Pure flat b = 3.8 mm drop-in (fits 4.0 mm rear notch either way up!).
- Front leg angled forward at bottom (zf_top=25.4 -> zf_bot=21.0, t=1.42 mm) so 100% of preload pushes
  squarely on the lower trigger blade (Y=139.6, 9.7 mm lever arm below pivot).
- Neutral torque ~40 N*mm (2.4x stronger than previous Plate 5 L32, ~5x stronger than stock!) while keeping
  rest stress ~31 MPa (< PETG 51 MPa yield) and generous coil gaps (+1.16 mm at 302.7 deg, +0.34 mm at 307 deg).
"""
import sys, pickle, numpy as np, trimesh, manifold3d
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

sys.path.insert(0, '/tmp/ChamberTriggerMap')
import tspring

# Load make_tilted_o4_chain and solve_tilted cleanly without running top-level sweep
src = open('/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/opt_object4_tilted.py').read()
src = src.split('print(f"{\'Tilted')[0]
ns = {}; exec(src, ns)
make_tilted_o4_chain = ns['make_tilted_o4_chain']
solve_tilted = ns['solve_tilted']

wall = pickle.load(open('/tmp/ChamberTriggerMap/wall.pkl', 'rb'))
R_frame, t_frame = pickle.load(open('/tmp/ChamberTriggerMap/obj4_frame.pkl', 'rb'))

# Winner parameters: t=1.42 mm, zf=[21.0->25.4], ytop=148.0, ybot=139.2, b=3.8 mm (pure flat drop-in!)
t = 1.42
zf_top, zf_bot = 25.4, 21.0
ytop, ybot = 148.0, 139.2
b = 3.8

# 1. Exact corotational FEA at ds=0.30
X_fe, meta = make_tilted_o4_chain(t=t, zf_top=zf_top, zf_bot=zf_bot, ytop=ytop, ybot=ybot,
                                  yfoot=135.8, zfoot_extra=2.2, yhook=151.5, zhook_end=28.13, ds=0.30)
res = solve_tilted(X_fe, meta, b=b, E=1950.0, th_list=(295.2, 302.7, 307.0))
print("=== object4_strong (PETG E=1950 MPa, b=3.8 mm pure flat drop-in) ===")
for th in (295.2, 302.7, 307.0):
    r = res[th]
    print(f"  th={th:5.1f}deg: T={r['torque']:5.1f} N*mm  F_push={r['F_push']:4.2f} N  y_cp={r['y_cp']:5.1f}  smax={r['smax']:5.1f} MPa ({r['eps_pct']:.2f}%)  gap={r['gap']:+.2f} mm")

# Check front stub placement at rest (295.2 deg)
pos_rest = res[295.2]['pos']
i_s2 = int(np.argmin(np.where(X_fe[:, 0] < meta['zm'], np.abs(pos_rest[:, 1] - 140.47), 999.0)))
print(f"Front stub root: free={X_fe[i_s2].round(2)} -> installed_rest={pos_rest[i_s2].round(2)}")
# At rest, front leg center at Y=140.5 is pos_rest[i_s2, 0] (~24.4).
# Trigger notch is Z in [21.5, 23.6], Y in [139.7, 141.3].
# With L_stub2_c = 2.0 mm (centerline) + ts2/2 = 0.52 mm -> installed stub tip at ~24.4 - 2.52 = 21.88 (cleanly inside 21.5..23.6 notch, zero bottom-out!)
L_stub2_c = 2.00
ts1, ts2 = 1.30, 1.04

# 2. High-res centerline for smooth STL export (ds=0.10)
X_hi, _ = make_tilted_o4_chain(t=t, zf_top=zf_top, zf_bot=zf_bot, ytop=ytop, ybot=ybot,
                               yfoot=135.8, zfoot_extra=2.2, yhook=151.5, zhook_end=28.13, ds=0.10)
s1_line = LineString([(meta['zr'], 147.0), (31.5 + 1.85 - ts1/2.0, 147.0)])
s2_line = LineString([(X_fe[i_s2, 0], X_fe[i_s2, 1]), (X_fe[i_s2, 0] - L_stub2_c, X_fe[i_s2, 1])])

poly_inst = unary_union([
    LineString(X_hi).buffer(t / 2.0, cap_style=1, join_style=1, quad_segs=12),
    s1_line.buffer(ts1 / 2.0, cap_style=1, quad_segs=10),
    s2_line.buffer(ts2 / 2.0, cap_style=1, quad_segs=10),
]).simplify(0.008, preserve_topology=True)
assert poly_inst.geom_type == 'Polygon' and poly_inst.is_valid

# Transform to Plate 5 build-plate coordinates
ext_inst = np.array(poly_inst.exterior.coords[:-1], dtype=np.float64)
ext_p5 = (ext_inst - t_frame) @ R_frame
p5_poly = Polygon(ext_p5)
if not p5_poly.exterior.is_ccw:
    ext_p5 = ext_p5[::-1]

cs = manifold3d.CrossSection([ext_p5.tolist()])
man = cs.extrude(b)
rm = man.to_mesh()
m_out = trimesh.Trimesh(vertices=np.array(rm.vert_properties[:, :3], dtype=np.float64),
                        faces=np.array(rm.tri_verts, dtype=np.int64), process=True)
assert m_out.is_watertight
out_stl = '/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/object4_strong.stl'
m_out.export(out_stl)
print(f"Exported object4_strong.stl: watertight={m_out.is_watertight}, vol={m_out.volume:.1f} mm^3, bounds={m_out.bounds.round(2).tolist()}")

o14 = trimesh.load('/tmp/ssb7/005_Object_14_0.stl')
p14 = o14.section([0,0,1],[0,0,2.0]).to_planar(to_2D=np.eye(4))[0].polygons_full[0]
print(f"Plate 5 gap between new Object_4 and Object_14 (at original pos): {p5_poly.distance(p14):.2f} mm")

# 3-panel visual check inside O17 + O2!
fig, axes = plt.subplots(1, 3, figsize=(15, 5.5))
for ax, title, th_plot, show_free in [
    (axes[0], 'Free vs Installed Rest (295.2 deg)', 295.2, True),
    (axes[1], 'Stock Full Pull (302.7 deg)', 302.7, False),
    (axes[2], 'Deep Relieved Pull (307.0 deg)', 307.0, False),
]:
    for g in (wall.geoms if hasattr(wall, 'geoms') else [wall]):
        xg, yg = g.exterior.xy
        ax.fill(xg, yg, color='#cccccc', alpha=0.8, edgecolor='#444')
    tp = tspring.trigger_poly(th_plot)
    xt, yt = tp.exterior.xy
    ax.fill(xt, yt, color='#ffddcc', alpha=0.5, edgecolor='#cc4400', lw=1.2, label=f'Trigger {th_plot}deg')
    if show_free:
        xf, yf = poly_inst.exterior.xy
        ax.plot(xf, yf, 'b--', lw=1.0, alpha=0.55, label='Free shape')
    r = res[th_plot]
    def_poly = LineString(r['pos']).buffer(t / 2.0, cap_style=1, join_style=1)
    xd, yd = def_poly.exterior.xy
    ax.fill(xd, yd, color='#22aa55', alpha=0.45)
    ax.plot(xd, yd, color='#006622', lw=1.5, label=f"T={r['torque']:.1f} Nmm, s={r['smax']:.0f}MPa, gap={r['gap']:+.2f}")
    # Also draw deformed front & rear stub approximate positions
    s2_d = r['pos'][i_s2]
    ax.plot([s2_d[0], s2_d[0]-L_stub2_c], [s2_d[1], s2_d[1]], color='#006622', lw=3.0)
    ax.plot([meta['zr'], 33.0], [147.0, 147.0], color='#006622', lw=3.5)
    ax.set_xlim(18, 36); ax.set_ylim(133, 154); ax.set_aspect('equal'); ax.grid(True, alpha=0.3); ax.legend(fontsize=7.5)
    ax.set_title(title)

plt.tight_layout()
plt.savefig('/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/object4_strong_check.png', dpi=150)
print("Saved object4_strong_check.png")
