import os, numpy as np, trimesh, manifold3d
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union
from shapely.affinity import translate
import sys
sys.path.insert(0, '/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/mag_catch_fix')
import opt_hotpc_const_stress as cs
import opt_hotpc_chamber as ch

OUT = "/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/mag_catch_fix"
H = 4.0
X0, YB0, YT0, X_TIP = 193.941, 197.041, 208.108, 229.824
YM = 0.5 * (YB0 + YT0)
rho_pc = 1.20e-3

def build_hotpc_candidate(nc, W0, ta, tj, tm, nx):
    x_start, x_end = 194.70, 227.00
    cell_L = (x_end - x_start) / nc
    nodes_fe, elems_fe, tel_fe, coe_fe, ib_fe, if_fe = cs.make_const_stress_dia(
        nc, W0, ta, tj, tm, 0.50, neck_x=nx, ns=16, x_start=x_start, x_end=x_end)
    nodes_cad, elems_cad, tel_cad, _, _, _ = cs.make_const_stress_dia(
        nc, W0, ta, tj, tm, 0.50, neck_x=nx, ns=24, x_start=x_start, x_end=x_end)

    segs = [LineString([(nodes_cad[i,0], YM+nodes_cad[i,1]), (nodes_cad[j,0], YM+nodes_cad[j,1])]).buffer(t/2.0, cap_style=1, quad_segs=10)
            for (i, j), t in zip(elems_cad, tel_cad)]
    hubs = [LineString([(x_start+(k+1)*cell_L-0.28, YM), (x_start+(k+1)*cell_L+0.28, YM)]).buffer(0.46, cap_style=1, quad_segs=10)
            for k in range(nc - 1)]

    # Slim 9.90 mm (+/-4.95 mm) anti-snag rail-glider rear tail (0.76 mm outer wings = 2 clean Arachne walls)
    rear_bar = Polygon([
        (X0, YM - 4.95),
        (X0 + 0.56, YM - 4.95),
        (X0 + 0.76, YM - 4.65),
        (X0 + 0.76, YM - 1.85),
        (X0 + 1.15, YM - 0.90),
        (X0 + 1.15, YM + 0.90),
        (X0 + 0.76, YM + 1.85),
        (X0 + 0.76, YM + 4.65),
        (X0 + 0.56, YM + 4.95),
        (X0, YM + 4.95),
    ]).buffer(0.15, join_style=1).buffer(-0.15, join_style=1)

    # Lightweight hollowed symmetric arrowhead: exact 4.0 mm flat front sear face, full 9.40 mm wings,
    # ~1.05 mm outer shell wall with teardrop weight-relief window in the dead center!
    hw = 9.40 / 2.0
    head_outer = Polygon([
        (X_TIP, YM - 2.00), (X_TIP, YM + 2.00),
        (227.95, YM + hw - 0.25), (227.45, YM + hw), (227.15, YM + hw),
        (227.00, YM + hw - 0.40), (227.20, YM + 1.15), (226.65, YM + 0.80),
        (226.65, YM - 0.80), (227.20, YM - 1.15), (227.00, YM - hw + 0.40),
        (227.15, YM - hw), (227.45, YM - hw), (227.95, YM - hw + 0.25),
    ]).buffer(0.18, join_style=1).buffer(-0.18, join_style=1)
    # Weight-relief cutout inside head (leaves >= 0.95 mm solid walls everywhere, zero sear weakening!)
    head_hole = Polygon([
        (228.75, YM - 1.05),
        (228.75, YM + 1.05),
        (227.85, YM + 2.15),
        (227.85, YM - 2.15),
    ]).buffer(0.25, join_style=1).buffer(-0.25, join_style=1)
    head_p = head_outer.difference(head_hole)

    poly = unary_union(segs + hubs + [rear_bar, head_p]).buffer(0).intersection(box(X0, YB0, X_TIP, YT0)).simplify(0.008, preserve_topology=True)
    assert poly.geom_type == 'Polygon' and poly.is_valid

    # Export to mesh to get exact true STL volume & mass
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

    r = ch.solve_ep_chamber(nodes_fe, elems_fe, tel_fe, ib_fe, if_fe, D=10.55, steps=70, W_ch=11.15, Fy_mid=0.30)
    m_g = m.volume * rho_pc
    vid = np.sqrt(2.0*(r['U']*1e-3)/(m_g*1e-3))
    vreal = np.sqrt(2.0 * 0.855 * max(0.0, (r['U'] - r['W_fric'])*1e-3) / (m_g*1e-3))

    pos = nodes_fe + np.column_stack([r['up'][0::3], r['up'][1::3]])
    cps = [unary_union([LineString([pos[i],pos[j]]).buffer(t/2,cap_style=1,quad_segs=5)
                        for (i,j),t,c in zip(elems_fe,tel_fe,coe_fe) if c==k]) for k in range(nc)]
    clip_t = box(180, 1.3, 240, 10)
    og = min(cps[k].intersection(clip_t).distance(cps[k+1].intersection(clip_t)) for k in range(nc-1))
    rb_rel = translate(rear_bar, yoff=-YM)
    rb_wing = rb_rel.intersection(box(X0 - 1, 2.2, X0 + 5, 10))
    c0_wing = cps[0].intersection(box(X0 - 1, 2.2, X0 + 10, 10))
    tail_gap = rb_wing.distance(c0_wing)
    if tail_gap == 0: tail_gap = -np.sqrt(rb_wing.intersection(c0_wing).area)

    return m, poly, r, m_g, vid, vreal, og, tail_gap, cps, rb_rel, nodes_fe, elems_fe, tel_fe, coe_fe

# Compare the two absolute best candidates with exact STL mass!
cands = [
    ("10c_094", 10, 10.50, 0.94, 0.94, 0.48, 0.28),
    ("9c_090",   9, 10.50, 0.90, 0.90, 0.48, 0.35),
]
results = []
for name, nc, W0, ta, tj, tm, nx in cands:
    res = build_hotpc_candidate(nc, W0, ta, tj, tm, nx)
    m, poly, r, m_g, vid, vreal, og, tg = res[:8]
    print(f"{name:10s}: ext={np.round(m.extents,2).tolist()} m={m_g:.3f}g | F={r['F']:.1f}N Fw={r['Fw_max']:.1f}N U={r['U']:.1f} Wfr={r['W_fric']:.1f} | "
          f"et={r['et']:.2f}% set={r['set']:.2f}mm outG={og:+.2f} tailG={tg:+.2f} | v_id={vid:.2f}m/s v_real={vreal:.2f}m/s ({vreal*3.28084:.0f}fps/{vreal*2.23694:.0f}mph)")
    results.append((name, nc, W0, ta, tj, tm, nx, res))

# Pick the winner: 10c_094 if outG >= +0.15 and lower strain, else 9c_090!
# Actually let's check both and export the cleaner, higher-margin winner as DiaDart_HotPC.stl!
best = results[0] if (results[0][7][6] >= 0.14 and results[0][7][7] >= 0.12) else results[1]
bname, nc, W0, ta, tj, tm, nx, res = best
m, poly, r, m_g, vid, vreal, og, tg, cps, rb_rel, nodes_fe, elems_fe, tel_fe, coe_fe = res
print(f"\n>>> SELECTED WINNER: {bname} ({nc}c W={W0} {ta}/{tj} tm={tm}) -> m={m_g:.3f}g, F={r['F']:.1f}N, U={r['U']:.1f}, et={r['et']:.2f}%, set={r['set']:.2f}mm, v_id={vid:.2f}m/s, v_real={vreal:.2f}m/s")

m.export(f"{OUT}/DiaDart_HotPC.stl")
m90 = m.copy(); c = m90.bounds.mean(axis=0)
m90.apply_transform(trimesh.transformations.translation_matrix([c[0],c[1],0]) @
                    trimesh.transformations.rotation_matrix(np.pi/2,[0,0,1]) @
                    trimesh.transformations.translation_matrix([-c[0],-c[1],0]))
assert m90.is_watertight
m90.export(f"{OUT}/DiaDart_HotPC_rot90.stl")

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.5, 4.4))
xe, ye = poly.exterior.xy
ax1.fill(xe, np.array(ye)-YM, color='#7c3aed', alpha=0.80, edgecolor='black', lw=0.7)
for inter in poly.interiors:
    xi, yi = inter.xy; ax1.fill(xi, np.array(yi)-YM, color='white', edgecolor='black', lw=0.7)
ax1.axhline(+4.20, color='r', ls='--', lw=0.9, label='Mag catch hole +/-4.20mm')
ax1.axhline(-4.20, color='r', ls='--', lw=0.9)
ax1.set_aspect('equal'); ax1.grid(True, alpha=0.3); ax1.legend(loc='upper right', fontsize=8)
ax1.set_title(f"DiaDart_HotPC ({nc}c Const-Stress {ta}/{tm}/{tj}, hollowed head, m={m_g:.3f}g)")

pos = nodes_fe + np.column_stack([r['up'][0::3], r['up'][1::3]])
all_c = unary_union(cps + [rb_rel] + [LineString([pos[i],pos[j]]).buffer(t/2,cap_style=1,quad_segs=5)
                                      for (i,j),t,c in zip(elems_fe,tel_fe,coe_fe) if c==-1])
for g in ([all_c] if all_c.geom_type=='Polygon' else list(all_c.geoms)):
    xc, yc = g.exterior.xy
    ax2.fill(xc, yc, color='#6366f1', alpha=0.78, edgecolor='#312e81', lw=0.7)
    for inter in g.interiors:
        xi, yi = inter.xy; ax2.fill(xi, yi, color='white', edgecolor='#312e81', lw=0.7)
ax2.axhline(+5.575, color='r', ls='--', label='11.15mm O17 wall'); ax2.axhline(-5.575, color='r', ls='--')
ax2.set_aspect('equal'); ax2.grid(True, alpha=0.3); ax2.legend(loc='upper right', fontsize=8)
ax2.set_title(f"Compressed D=10.55mm (Fy=0.3N: Fw={r['Fw_max']:.1f}N, outG={og:+.2f}, tailG={tg:+.2f}, v_real={vreal:.1f}m/s)")
plt.tight_layout()
plt.savefig(f"{OUT}/diadart_hotpc_verify.png", dpi=150)
print("Saved diadart_hotpc_verify.png")
