import os, json, copy, shutil, numpy as np, trimesh, manifold3d
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union
from shapely.affinity import translate
import sys
sys.path.insert(0, '/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/mag_catch_fix')
import opt_diadart_pla as opt

OUT = "/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/mag_catch_fix"
H = 4.0
X0, YB0, YT0, X_TIP = 193.941, 197.041, 208.108, 229.824
YM = 0.5 * (YB0 + YT0)
E_pla, rho_pla, syt_pla, syc_pla = 2750.0, 1.24e-3, 46.0, 66.0

# Winner: 12-cell tapered diamond (0.74/0.45/0.70, W=10.35, neck_x=0.28)
nc, W0, ta, tf, tj, nx = 12, 10.35, 0.74, 0.45, 0.70, 0.28
x_start, x_end = 194.75, 226.75
cell_L = (x_end - x_start) / nc

nodes_fe, elems_fe, tel_fe, coe_fe, ib_fe, if_fe = opt.make_pla_graph(nc, W0, ta, tf, tj, neck_x=nx, ns=14)
nodes_cad, elems_cad, tel_cad, _, _, _ = opt.make_pla_graph(nc, W0, ta, tf, tj, neck_x=nx, ns=22)

segs = [LineString([(nodes_cad[i,0], YM+nodes_cad[i,1]), (nodes_cad[j,0], YM+nodes_cad[j,1])]).buffer(t/2.0, cap_style=1, quad_segs=10)
        for (i, j), t in zip(elems_cad, tel_cad)]
hubs = [LineString([(x_start+(k+1)*cell_L-0.26, YM), (x_start+(k+1)*cell_L+0.26, YM)]).buffer(0.42, cap_style=1, quad_segs=10)
        for k in range(nc - 1)]

# 9.90 mm (+/-4.95 mm) anti-snag rail-glider rear tail (matches PETG & PC DiaDarts!)
rear_bar = Polygon([
    (X0, YM - 4.95),
    (X0 + 0.58, YM - 4.95),
    (X0 + 0.78, YM - 4.65),
    (X0 + 0.78, YM - 1.80),
    (X0 + 1.15, YM - 0.85),
    (X0 + 1.15, YM + 0.85),
    (X0 + 0.78, YM + 1.80),
    (X0 + 0.78, YM + 4.65),
    (X0 + 0.58, YM + 4.95),
    (X0, YM + 4.95),
]).buffer(0.16, join_style=1).buffer(-0.16, join_style=1)

hw = 9.40 / 2.0
head_p = Polygon([
    (X_TIP, YM - 2.00), (X_TIP, YM + 2.00),
    (227.80, YM + hw - 0.25), (227.30, YM + hw), (226.95, YM + hw),
    (226.80, YM + hw - 0.40), (227.00, YM + 1.15), (226.40, YM + 0.75),
    (226.40, YM - 0.75), (227.00, YM - 1.15), (226.80, YM - hw + 0.40),
    (226.95, YM - hw), (227.30, YM - hw), (227.80, YM - hw + 0.25),
]).buffer(0.18, join_style=1).buffer(-0.18, join_style=1)

poly = unary_union(segs + hubs + [rear_bar, head_p]).buffer(0).intersection(box(X0, YB0, X_TIP, YT0)).simplify(0.008, preserve_topology=True)
assert poly.geom_type == 'Polygon' and poly.is_valid

# Export watertight STLs
ext = np.array(poly.exterior.coords[:-1], dtype=np.float64)
if not poly.exterior.is_ccw: ext = ext[::-1]
rings = [ext.tolist()]
for inter in poly.interiors:
    ic = np.array(inter.coords[:-1], dtype=np.float64)
    if inter.is_ccw: ic = ic[::-1]
    rings.append(ic.tolist())
rm = manifold3d.CrossSection(rings).extrude(H).to_mesh()
m = trimesh.Trimesh(vertices=np.array(rm.vert_properties[:,:3], dtype=np.float64),
                    faces=np.array(rm.tri_verts, dtype=np.int64), process=False)
assert m.is_watertight
m.export(f"{OUT}/DiaDart_PLA.stl")
m90 = m.copy(); c = m90.bounds.mean(axis=0)
m90.apply_transform(trimesh.transformations.translation_matrix([c[0],c[1],0]) @
                    trimesh.transformations.rotation_matrix(np.pi/2,[0,0,1]) @
                    trimesh.transformations.translation_matrix([-c[0],-c[1],0]))
assert m90.is_watertight
m90.export(f"{OUT}/DiaDart_PLA_rot90.stl")

# Run exact FEA + check true STL mass, inter-cell gap, tail-to-cell0 gap!
r = opt.solve_ep(nodes_fe, elems_fe, tel_fe, ib_fe, if_fe, D=10.55, steps=70)
m_g = m.volume * rho_pla
vid = np.sqrt(2.0*(r['U']*1e-3)/(m_g*1e-3))
vreal = vid * 0.923

pos = nodes_fe + np.column_stack([r['up'][0::3], r['up'][1::3]])
cps = [unary_union([LineString([pos[i],pos[j]]).buffer(t/2,cap_style=1,quad_segs=6)
                    for (i,j),t,c in zip(elems_fe,tel_fe,coe_fe) if c==k]) for k in range(nc)]
clip_t = box(180, 1.3, 240, 10)
og = min(cps[k].intersection(clip_t).distance(cps[k+1].intersection(clip_t)) for k in range(nc-1))

rb_rel = translate(rear_bar, yoff=-YM)
rb_wing = rb_rel.intersection(box(X0 - 1, 2.2, X0 + 5, 10))
c0_wing = cps[0].intersection(box(X0 - 1, 2.2, X0 + 10, 10))
tail_c0_gap = rb_wing.distance(c0_wing)
if tail_c0_gap == 0:
    tail_c0_gap = -np.sqrt(rb_wing.intersection(c0_wing).area)

print(f"FINAL DiaDart_PLA_12c (0.74/0.45/0.70, W=10.35):")
print(f"  ext={np.round(m.extents,2).tolist()}, vol={m.volume:.1f} mm^3, true STL mass={m_g:.3f} g")
print(f"  F={r['F']:.1f} N, U_rec={r['U']:.1f} N*mm, et={r['et']:.2f}%, set={r['set']:.2f} mm, Wc={r['Wc']:.2f} mm")
print(f"  outG={og:+.2f} mm, tail_c0_gap={tail_c0_gap:+.2f} mm")
print(f"  v_ideal={vid:.2f} m/s, est_real={vreal:.2f} m/s ({vreal*3.28084:.0f} fps / {vreal*2.23694:.0f} mph)")

# Save visual verify plot
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 4.2))
xe, ye = poly.exterior.xy
ax1.fill(xe, np.array(ye)-YM, color='#10b981', alpha=0.75, edgecolor='black', lw=0.7)
for inter in poly.interiors:
    xi, yi = inter.xy; ax1.fill(xi, np.array(yi)-YM, color='white', edgecolor='black', lw=0.7)
ax1.axhline(+4.20, color='r', ls='--', lw=0.9, label='Mag catch hole +/-4.20mm')
ax1.axhline(-4.20, color='r', ls='--', lw=0.9)
ax1.set_aspect('equal'); ax1.grid(True, alpha=0.3); ax1.legend(loc='upper right', fontsize=8)
ax1.set_title(f"DiaDart_PLA_12c Uncompressed (9.90mm tail, m={m_g:.3f}g)")

all_c = unary_union(cps + [rb_rel] + [LineString([pos[i],pos[j]]).buffer(t/2,cap_style=1,quad_segs=6)
                                      for (i,j),t,c in zip(elems_fe,tel_fe,coe_fe) if c==-1])
for g in ([all_c] if all_c.geom_type=='Polygon' else list(all_c.geoms)):
    xc, yc = g.exterior.xy
    ax2.fill(xc, yc, color='steelblue', alpha=0.75, edgecolor='navy', lw=0.7)
    for inter in g.interiors:
        xi, yi = inter.xy; ax2.fill(xi, yi, color='white', edgecolor='navy', lw=0.7)
ax2.axhline(+5.575, color='r', ls='--'); ax2.axhline(-5.575, color='r', ls='--')
ax2.set_aspect('equal'); ax2.grid(True, alpha=0.3)
ax2.set_title(f"Compressed D=10.55mm (tail_gap={tail_c0_gap:+.2f}, outG={og:+.2f}, Wc={r['Wc']:.2f}, vid={vid:.2f}m/s)")
plt.tight_layout()
plt.savefig(f"{OUT}/diadart_pla_verify.png", dpi=150)
print("Saved diadart_pla_verify.png")
